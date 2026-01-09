from flask import request, current_app
from flask_jwt_extended import jwt_required, current_user
from . import api
from .utils import success, error
from .. import db, redis_client
from ..utils import TimeUtil
from ..models import Exam, Question, ExamQuestion, QuestionType, Submission, SubmissionAnswer, UserType, User
from ..decorators import admin_required
from ..email import send_email
from datetime import datetime, timedelta, timezone
from sqlalchemy import or_
import json

# --- Exam Management ---
TZ_SH = TimeUtil.TZ_SH

@api.route('/exam/list', methods=['GET'])
@jwt_required()
def list_exams():
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    participated = request.args.get('participated')  # started / not_started
    query = Exam.query
    if not current_user.is_administrator():
        # 1. Status: published or ongoing
        query = query.filter(Exam.status.in_(['published', 'ongoing']))
        
        # 2. User Type Permission
        if current_user.user_type_id:
            query = query.filter(or_(~Exam.allowed_user_types.any(), Exam.allowed_user_types.any(id=current_user.user_type_id)))
        else:
            query = query.filter(~Exam.allowed_user_types.any())
        
        # 3. Participation filter (for current user)
        if participated == 'started':
            query = query.filter(Exam.submissions.any(Submission.user_id == current_user.id))
        elif participated == 'not_started':
            query = query.filter(~Exam.submissions.any(Submission.user_id == current_user.id))
        
    pagination = query.order_by(Exam.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)
        
    rows = []
    for e in pagination.items:
        d = e.to_dict()
        if not current_user.is_administrator():
            sub = e.submissions.filter(Submission.user_id == current_user.id).first()
            d['has_started'] = (sub is not None)
            d['is_submitted'] = (sub is not None and sub.submit_time is not None)
        rows.append(d)
        
    return success({
        'total': pagination.total,
        'rows': rows
    })

@api.route('/exam/<int:id>', methods=['GET'])
@jwt_required()
def get_exam(id):
    exam = Exam.query.get_or_404(id)
    if not current_user.is_administrator():
        if exam.status == 'draft':
            return error('考试不存在或未发布', 404)
        
        # Check User Type
        allowed_ids = [t.id for t in exam.allowed_user_types]
        if allowed_ids and current_user.user_type_id not in allowed_ids:
             return error('您所在的组无法参加此考试', 403)

    data = exam.to_dict()
    if current_user.is_administrator():
        data['questions'] = [eq.question.to_dict() for eq in exam.questions]
        
    return success(data)

@api.route('/exam', methods=['POST'])
@jwt_required()
@admin_required
def create_exam():
    data = request.json
    exam = Exam(
        title=data.get('title'),
        description=data.get('description'),
        start_time=TimeUtil.to_shanghai(data.get('start_time')) if data.get('start_time') else None,
        duration_minutes=data.get('duration_minutes', 60),
        status=data.get('status', 'draft') if data.get('status') in ['draft','published'] else 'draft',
        created_by=current_user.id
    )
    
    # Allowed User Types
    type_ids = data.get('allowedUserTypeIds', data.get('allowed_user_types', []))
    if type_ids is None:
        type_ids = []
    if type_ids:
        types = UserType.query.filter(UserType.id.in_(type_ids)).all()
        exam.allowed_user_types = types

    settings = {
        'fullscreen_required': data.get('fullscreen_required', False),
        'max_tab_switches': data.get('max_tab_switches', 3),
        'no_copy_paste': data.get('no_copy_paste', False)
    }
    exam.settings = json.dumps(settings)
    db.session.add(exam)
    db.session.commit()
    
    # Notify when published
    if exam.status == 'published':
        _notify_exam_published(exam)
    
    return success(exam.to_dict(), '考试创建成功')

@api.route('/exam/<int:id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_exam(id):
    exam = Exam.query.get_or_404(id)
    data = request.json
    if exam.status in ['published', 'ongoing', 'ended']:
        return error('当前状态无法进行修改操作', 400)
    old_status = exam.status
    
    exam.title = data.get('title', exam.title)
    exam.description = data.get('description', exam.description)
    exam.duration_minutes = data.get('duration_minutes', exam.duration_minutes)
    if 'start_time' in data:
        exam.start_time = TimeUtil.to_shanghai(data.get('start_time')) if data.get('start_time') else None
    if 'status' in data and data.get('status') in ['draft', 'published']:
        # 允许从草稿发布，一旦发布后不再允许更新
        exam.status = data.get('status')
        
    has_type_field = 'allowedUserTypeIds' in data or 'allowed_user_types' in data
    if has_type_field:
        type_ids = data.get('allowedUserTypeIds', data.get('allowed_user_types', []))
        if type_ids is None:
            type_ids = []
        types = UserType.query.filter(UserType.id.in_(type_ids)).all() if type_ids else []
        exam.allowed_user_types = types
    
    settings = exam.get_settings()
    if 'fullscreen_required' in data: settings['fullscreen_required'] = data['fullscreen_required']
    if 'max_tab_switches' in data: settings['max_tab_switches'] = data['max_tab_switches']
    if 'no_copy_paste' in data: settings['no_copy_paste'] = data['no_copy_paste']
    exam.settings = json.dumps(settings)
    
    db.session.commit()
    
    # Status changed to published
    if old_status != 'published' and exam.status == 'published':
        _notify_exam_published(exam)
    
    return success(exam.to_dict(), '考试更新成功')

@api.route('/exam/<int:id>/publish', methods=['POST'])
@jwt_required()
@admin_required
def publish_exam(id):
    try:
        exam = Exam.query.get_or_404(id)
        
        if exam.status != 'draft':
            return error('只有草稿状态的考试可以发布', 400)
            
        # Calculate total points
        total_points = 0
        for eq in exam.questions:
            if eq.question:
                # Use override score if present, else default
                pts = eq.score if eq.score is not None else (eq.question.points or 0)
                total_points += pts
        
        if total_points < 60 or total_points > 100:
            return error(f'考试发布失败：当前总分为 {total_points}，必须在 60-100 分之间', 400)
            
        exam.status = 'published'
        db.session.commit()
        
        # Notify
        try:
            _notify_exam_published(exam)
        except Exception as e:
            current_app.logger.error(f"Notify failed: {e}")
        
        return success(msg='考试发布成功')
    except Exception as e:
        current_app.logger.error(f"Publish failed: {e}")
        import traceback
        traceback.print_exc()
        return error(f"系统错误: {str(e)}", 500)

@api.route('/exam/<int:id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_exam(id):
    exam = Exam.query.get_or_404(id)
    if exam.status != 'draft':
        return error('只有草稿状态的考试可以删除', 400)
    db.session.delete(exam)
    db.session.commit()
    return success(msg='考试已删除')

# --- Student Exam Flow ---

@api.route('/exam/<int:id>/start', methods=['POST'])
@jwt_required()
def start_exam(id):
    exam = Exam.query.get_or_404(id)
    
    # Permission check (reused logic from get_exam, can be refactored)
    if exam.status != 'ongoing' and exam.status != 'published':
        return error('考试不在进行中', 403)
        
    allowed_ids = [t.id for t in exam.allowed_user_types]
    if allowed_ids and current_user.user_type_id not in allowed_ids:
         return error('您所在的组无法参加此考试', 403)
         
    # Check time
    now = TimeUtil.to_shanghai(TimeUtil.now())
    start_dt = exam.start_time
    end_dt = None
    if start_dt:
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=TZ_SH)
        else:
            start_dt = start_dt.astimezone(TZ_SH)
        if exam.duration_minutes:
            end_dt = start_dt + timedelta(minutes=int(exam.duration_minutes))
    if start_dt and now < start_dt:
        return error('考试尚未开始', 403)
    if end_dt and now >= end_dt:
        return error('考试已结束', 403)

    # Check existing submission
    submission = Submission.query.filter_by(user_id=current_user.id, exam_id=id).first()
    if not submission:
        submission = Submission(
            user_id=current_user.id,
            exam_id=id,
            start_time=now,
            status='ongoing' # Reuse status or use specific logic
        )
        db.session.add(submission)
        db.session.commit()
        
        # Initialize Redis Session
        # key: exam:submission:{submission_id}:answers (Hash)
        redis_client.delete(f"exam:submission:{submission.id}:answers")
        
        # Set expiry for Redis key based on exam duration + buffer
    else:
        if submission.submit_time or submission.status in ['pending', 'graded']:
            return error('考试已提交，无法再次进入', 400)
    redis_client.expire(f"exam:submission:{submission.id}:answers", (exam.duration_minutes + 15) * 60)

    # Prepare Questions Data
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam.id).order_by(ExamQuestion.order).all()
    questions_data = []
    for eq in exam_questions:
        q_dict = eq.question.to_dict()
        extra = eq.question.get_extra()
        # Remove answer key for students
        if 'answer' in extra: del extra['answer']
        if 'correct_answer' in extra: del extra['correct_answer']
        if 'test_cases' in extra: del extra['test_cases'] # Hide test cases for code questions
        
        q_dict['extra_data'] = extra
        questions_data.append(q_dict)

    return success({
        'submissionId': submission.id,
        'startTime': TimeUtil.format(submission.start_time),
        'duration': exam.duration_minutes,
        'exam': exam.to_dict(),
        'questions': questions_data
    })

@api.route('/exam/submit-answer', methods=['POST'])
@jwt_required()
def submit_answer():
    data = request.json
    submission_id = data.get('submissionId')
    question_id = data.get('questionId')
    content = data.get('content') # Answer content
    
    if not all([submission_id, question_id, content]):
        return error('参数不完整', 400)
        
    submission = Submission.query.get_or_404(submission_id)
    if submission.user_id != current_user.id:
        return error('无权操作', 403)
    
    # Save to Redis
    key = f"exam:submission:{submission.id}:answers"
    redis_client.hset(key, str(question_id), content)
    
    return success()

@api.route('/exam/<int:id>/finish', methods=['POST'])
@jwt_required()
def finish_exam(id):
    data = request.json
    submission_id = data.get('submissionId')
    
    submission = Submission.query.get_or_404(submission_id)
    if submission.user_id != current_user.id or submission.exam_id != id:
        return error('无权操作', 403)
        
    if submission.status != 'ongoing':
         return error('考试已提交', 400)
    
    # Save/Update answers from request if provided (Support for "Submit All" flow)
    if 'answers' in data and isinstance(data['answers'], dict):
        key = f"exam:submission:{submission.id}:answers"
        # Convert all values to strings as Redis stores strings
        answers_to_store = {k: str(v) for k, v in data['answers'].items() if v is not None}
        if answers_to_store:
            redis_client.hmset(key, answers_to_store)

    # Retrieve answers from Redis
    key = f"exam:submission:{submission.id}:answers"
    raw_answers = redis_client.hgetall(key)
    
    answers_map = {int(k.decode()): v.decode() for k, v in raw_answers.items()}
    
    # Process answers
    total_score = 0
    has_manual_grading = False
    
    exam = Exam.query.get(id)
    # Iterate over all questions to ensure manual grading status is set even if unanswered
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam.id).order_by(ExamQuestion.order).all()
    
    # Clear existing answers if any (to support re-submit logic if needed, though usually one-shot)
    # SubmissionAnswer.query.filter_by(submission_id=submission.id).delete()
    
    for eq in exam_questions:
        question = eq.question
        q_id = question.id
        content = answers_map.get(q_id)
        
        score = 0
        
        # Auto-grade Choice
        if question.question_type == QuestionType.CHOICE:
            if content:
                extra = question.get_extra()
                correct = extra.get('correct_answer')
                if correct and content == correct:
                    score = question.points
        
        # Programming Question & Fill/Short Answer -> Manual Grading
        elif question.question_type in [QuestionType.CODE, QuestionType.ESSAY]:
            has_manual_grading = True
            
        total_score += score
        
        # Save Answer to DB if content exists
        if content is not None:
            # Check if exists
            ans = SubmissionAnswer.query.filter_by(submission_id=submission.id, question_id=q_id).first()
            if not ans:
                ans = SubmissionAnswer(submission_id=submission.id, question_id=q_id)
            
            ans.content = content
            ans.score = score
            db.session.add(ans)
            
    submission.submit_time = TimeUtil.now()
    submission.total_score = total_score
    submission.status = 'pending' if has_manual_grading else 'graded'
    
    db.session.commit()
    
    # Cleanup Redis
    redis_client.delete(key)
    
    return success({
        'msg': '考试提交成功',
        'submissionId': submission.id,
        'status': submission.status,
        'totalScore': submission.total_score if submission.status == 'graded' else None
    })

@api.route('/exam/<int:id>/stats', methods=['GET'])
@jwt_required()
@admin_required
def get_exam_stats(id):
    exam = Exam.query.get_or_404(id)
    
    # Filter by allowed user types
    allowed_user_ids = []
    if exam.allowed_user_types:
        for ut in exam.allowed_user_types:
            users = ut.users.all()
            allowed_user_ids.extend([u.id for u in users])
            
    query = Submission.query.filter_by(exam_id=id).filter(Submission.status == 'graded')
    
    if allowed_user_ids:
        query = query.filter(Submission.user_id.in_(allowed_user_ids))
        
    submissions = query.all()
    
    # Only count graded submissions as "Total Submissions" in the context of stats
    # to avoid confusion when manual grading is pending.
    total_submissions = len(submissions)
    graded_submissions = len(submissions)
    
    if not submissions:
        return success({
            'total_submissions': total_submissions,
            'graded_submissions': graded_submissions,
            'avg_score': 0,
            'max_score': 0,
            'min_score': 0,
            'pass_rate': 0,
            'distribution': []
        })
        
    scores = [s.total_score for s in submissions]
    avg_score = sum(scores) / len(scores)
    max_score = max(scores)
    min_score = min(scores)
    
    total_points = sum([eq.question.points for eq in exam.questions])
    pass_score = total_points * 0.6
    passed_count = sum(1 for s in scores if s >= pass_score)
    pass_rate = (passed_count / len(scores)) * 100
    
    distribution = {
        '0-60%': 0,
        '60-70%': 0,
        '70-80%': 0,
        '80-90%': 0,
        '90-100%': 0
    }
    
    for s in scores:
        percentage = (s / total_points) * 100 if total_points > 0 else 0
        if percentage < 60:
            distribution['0-60%'] += 1
        elif percentage < 70:
            distribution['60-70%'] += 1
        elif percentage < 80:
            distribution['70-80%'] += 1
        elif percentage < 90:
            distribution['80-90%'] += 1
        else:
            distribution['90-100%'] += 1
            
    return success({
        'total_submissions': total_submissions,
        'graded_submissions': graded_submissions,
        'avg_score': round(avg_score, 2),
        'max_score': max_score,
        'min_score': min_score,
        'pass_rate': round(pass_rate, 2),
        'distribution': distribution
    })

# --- Question Management ---

@api.route('/exam/question/list', methods=['GET'])
@jwt_required()
@admin_required
def list_exam_questions():
    exam_id = request.args.get('examId', type=int)
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    
    if not exam_id:
        return error('请指定考试ID', 400)
        
    query = ExamQuestion.query.filter_by(exam_id=exam_id).order_by(ExamQuestion.order)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    rows = []
    for eq in pagination.items:
        q_dict = eq.question.to_dict()
        q_dict['order'] = eq.order
        if eq.score is not None:
            q_dict['points'] = eq.score
        rows.append(q_dict)
        
    return success({
        'total': pagination.total,
        'rows': rows
    })

def _notify_exam_published(exam):
    try:
        frontend_url = current_app.config.get('FRONTEND_URL', 'http://localhost')
        link = f"{frontend_url}/my-exam/do?examId={exam.id}"
        users = []
        if exam.allowed_user_types:
            for ut in exam.allowed_user_types:
                users.extend(ut.users.filter_by(status='approved').all())
        else:
            users = User.query.filter_by(status='approved').all()
        # Deduplicate by email
        sent_emails = set()
        for u in users:
            if not u.email or u.email in sent_emails:
                continue
            send_email(u.email, '新考试发布通知', 'exam/email/published',
                       user=u, exam=exam.to_dict(), exam_start_time=TimeUtil.format(exam.start_time), link=link)
            sent_emails.add(u.email)
    except Exception as e:
        current_app.logger.error(f"Publish notify failed: {e}")

def _process_exam_status():
    now = TimeUtil.now()
    exams = Exam.query.filter(Exam.status.in_(['published','ongoing']), Exam.start_time != None).all()
    count = 0
    for exam in exams:
        try:
            settings = exam.get_settings()
            start_dt = exam.start_time
            if start_dt:
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=TZ_SH)
                else:
                    start_dt = start_dt.astimezone(TZ_SH)
            
            # Auto switch to ongoing during exam window
            if start_dt and exam.duration_minutes:
                end_dt = start_dt + timedelta(minutes=int(exam.duration_minutes))
                if now >= start_dt and now < end_dt and exam.status != 'ongoing':
                    exam.status = 'ongoing'
                if now >= end_dt and exam.status != 'ended':
                    exam.status = 'ended'
                    subs = Submission.query.filter_by(exam_id=exam.id).filter(Submission.submit_time == None).all()
                    for submission in subs:
                        try:
                            key = f"exam:submission:{submission.id}:answers"
                            raw_answers = redis_client.hgetall(key)
                            answers_map = {int(k.decode()): v.decode() for k, v in raw_answers.items()}
                            total_score = 0
                            has_manual_grading = False
                            exam_questions = {eq.question_id: eq.question for eq in exam.questions}
                            for q_id, content in answers_map.items():
                                question = exam_questions.get(q_id)
                                if not question:
                                    continue
                                score = 0
                                if question.question_type == QuestionType.CHOICE:
                                    extra = question.get_extra()
                                    correct = extra.get('correct_answer')
                                    if correct and content == correct:
                                        score = question.points
                                elif question.question_type in [QuestionType.CODE, QuestionType.ESSAY]:
                                    has_manual_grading = True
                                else:
                                    has_manual_grading = True
                                total_score += score
                                ans = SubmissionAnswer.query.filter_by(submission_id=submission.id, question_id=q_id).first()
                                if not ans:
                                    ans = SubmissionAnswer(submission_id=submission.id, question_id=q_id)
                                ans.content = content
                                ans.score = score

                                db.session.add(ans)
                            submission.submit_time = now
                            submission.total_score = total_score
                            submission.status = 'pending' if has_manual_grading else 'graded'
                            db.session.add(submission)
                            redis_client.delete(key)
                        except Exception as e:
                            current_app.logger.error(f"Force submit failed: {e}")
                    db.session.add(exam)
        except Exception as e:
            current_app.logger.error(f"Exam status process failed: {e}")
    db.session.commit()
    return count

@api.route('/admin/cron/dispatch-reminders', methods=['POST'])
@jwt_required()
@admin_required
def dispatch_reminders():
    count = _process_exam_status()
    return success({'count': count}, '考试状态处理完成')

def scheduler_tick():
    try:
        _process_exam_status()
    except Exception as e:
        current_app.logger.error(f"Scheduler tick failed: {e}")

@api.route('/admin/exam/<int:id>/submissions', methods=['GET'])
@jwt_required()
@admin_required
def list_exam_submissions(id):
    exam = Exam.query.get_or_404(id)
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    participated = request.args.get('participated')  # started / not_started
    username = request.args.get('userName')
    allowed_ids = [ut.id for ut in exam.allowed_user_types]
    query = User.query.filter(User.status == 'approved')
    if allowed_ids:
        query = query.filter(User.user_type_id.in_(allowed_ids))
    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if participated == 'started':
        query = query.filter(User.submissions.any(Submission.exam_id == id))
    elif participated == 'not_started':
        query = query.filter(~User.submissions.any(Submission.exam_id == id))
    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    rows = []
    for u in pagination.items:
        d = u.to_dict()
        sub = u.submissions.filter_by(exam_id=id).order_by(Submission.start_time.desc()).first()
        d['participated'] = sub is not None
        d['participatedStartTime'] = TimeUtil.format(sub.start_time) if sub and sub.start_time else None
        d['participationStatus'] = sub.status if sub else None
        rows.append(d)
    return success({
        'total': pagination.total,
        'rows': rows
    })

@api.route('/exam/question', methods=['POST'])
@jwt_required()
@admin_required
def add_exam_question():
    data = request.json
    exam_id = data.get('exam_id')
    question_id = data.get('question_id')
    
    exam = Exam.query.get_or_404(exam_id)
    if exam.status in ['published', 'ongoing', 'ended']:
        return error('当前状态无法编辑题目', 400)
    
    question = None
    if question_id:
        # Link existing
        question = Question.query.get_or_404(question_id)
    else:
        # Create new and link
        extra = {}
        q_type = data.get('question_type')
        if q_type == QuestionType.CHOICE:
            extra['options'] = data.get('options', [])
            extra['correct_answer'] = data.get('correct_answer')
        elif q_type == QuestionType.CODE:
            extra['language'] = data.get('language', 'python')
            extra['template'] = data.get('template', '')
        else:
            extra['correct_answer'] = data.get('correct_answer')

        question = Question(
            content=data.get('content'),
            question_type=q_type,
            points=data.get('points', 10),
            extra_data=json.dumps(extra)
        )
        db.session.add(question)
        db.session.flush()

    # Link to exam
    # Check if already linked
    exists = ExamQuestion.query.filter_by(exam_id=exam.id, question_id=question.id).first()
    if exists:
        return error('该题目已在试卷中', 400)
        
    count = ExamQuestion.query.filter_by(exam_id=exam.id).count()
    link = ExamQuestion(exam=exam, question=question, order=count+1)
    db.session.add(link)
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise e
    
    return success(question.to_dict(), '题目添加成功')

@api.route('/exam/<int:exam_id>/question/<int:question_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def remove_exam_question(exam_id, question_id):
    exam = Exam.query.get_or_404(exam_id)
    if exam.status in ['published', 'ongoing', 'ended']:
        return error('当前状态无法删除题目', 400)
        
    link = ExamQuestion.query.filter_by(exam_id=exam_id, question_id=question_id).first()
    if link:
        db.session.delete(link)
        db.session.commit()
        return success(msg='题目已移出试卷')
    return error('题目不在试卷中', 404)

# 管理端：考试详情（含题目，只读）
@api.route('/exam/<int:id>/detail', methods=['GET'])
@jwt_required()
@admin_required
def exam_detail(id):
    exam = Exam.query.get_or_404(id)
    data = exam.to_dict()
    data['questions'] = [eq.question.to_dict() for eq in exam.questions]
    return success(data)
# --- History & Grading ---

@api.route('/history', methods=['GET'])
@jwt_required()
def my_history():
    user_id = request.args.get('userId', type=int)
    if user_id and current_user.is_administrator():
        target_id = user_id
    else:
        target_id = current_user.id
        
    submissions = Submission.query.filter_by(user_id=target_id).order_by(Submission.submit_time.desc()).all()
    
    # Calculate stats if admin requesting for specific user
    if user_id and current_user.is_administrator():
        total = len(submissions)
        graded = sum(1 for s in submissions if s.status == 'graded')
        scores = [s.total_score for s in submissions if s.status == 'graded']
        avg = round(sum(scores) / len(scores), 2) if scores else 0
        return success({
            'list': [s.to_dict() for s in submissions],
            'stats': {
                'total': total,
                'graded': graded,
                'avg_score': avg,
                'max_score': max(scores) if scores else 0,
                'min_score': min(scores) if scores else 0
            }
        })
        
    return success([s.to_dict() for s in submissions])

@api.route('/submission/<int:id>', methods=['GET'])
@jwt_required()
def get_submission(id):
    submission = Submission.query.get_or_404(id)
    if submission.user_id != current_user.id and not current_user.is_administrator():
        return error('无权查看', 403)
    if not current_user.is_administrator() and submission.status != 'graded':
        return error('仅已批改的记录可查看', 403)
        
    data = submission.to_dict(include_answers=True)
    return success(data)

@api.route('/admin/grading/list', methods=['GET'])
@jwt_required()
@admin_required
def grading_list():
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    student_name = request.args.get('studentName')
    user_type_id = request.args.get('userTypeId', type=int)
    status = request.args.get('status')
    
    query = Submission.query.filter(Submission.submit_time != None)
    if student_name is not None or user_type_id is not None:
        query = query.join(User, Submission.user_id == User.id)
    if student_name:
        query = query.filter(User.username.ilike(f'%{student_name}%'))
    if user_type_id is not None:
        query = query.filter(User.user_type_id == user_type_id)
    if status in ['pending', 'graded']:
        query = query.filter(Submission.status == status)
        
    query = query.order_by(Submission.submit_time.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return success({
        'total': pagination.total,
        'rows': [s.to_dict() for s in pagination.items]
    })

@api.route('/admin/grading/<int:id>', methods=['POST'])
@jwt_required()
@admin_required
def grade_submission(id):
    submission = Submission.query.get_or_404(id)
    data = request.json
    
    scores = data.get('scores', {})
    comments = data.get('comments', {})
    
    total_score = 0
    for ans in submission.answers:
        aid = str(ans.id)
        if aid in scores:
            ans.score = float(scores[aid])
        if aid in comments:
            ans.comment = comments[aid]
        total_score += ans.score
        
    submission.total_score = total_score
    submission.status = 'graded'
    submission.admin_feedback = data.get('admin_feedback')
    db.session.commit()
    
    try:
        send_email(submission.student.email, '考试已评分', 'auth/email/graded', submission=submission)
    except:
        pass
        
    return success(msg='评分已保存')
