from flask import request, current_app
from flask_jwt_extended import jwt_required
from . import api
from .utils import success, error
from .. import db
from ..models import Question, QuestionType, ExamQuestion
from ..decorators import admin_required
import json
from sqlalchemy import or_

@api.route('/question/list', methods=['GET'])
@jwt_required()
@admin_required
def list_questions():
    page = request.args.get('pageNum', 1, type=int)
    per_page = request.args.get('pageSize', 10, type=int)
    keyword = request.args.get('keyword')
    q_type = request.args.get('question_type')
    
    query = Question.query
    
    if keyword:
        query = query.filter(Question.content.like(f'%{keyword}%'))
    if q_type:
        query = query.filter(Question.question_type == q_type)
        
    pagination = query.order_by(Question.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)
        
    return success({
        'total': pagination.total,
        'rows': [q.to_dict() for q in pagination.items]
    })

@api.route('/question', methods=['POST'])
@jwt_required()
@admin_required
def create_question():
    data = request.json
    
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
    db.session.commit()
    
    return success(question.to_dict(), '题目创建成功')

@api.route('/question/<int:id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_question_info(id):
    question = Question.query.get_or_404(id)
    data = request.json
    
    question.content = data.get('content', question.content)
    question.points = data.get('points', question.points)
    question.question_type = data.get('question_type', question.question_type)
    
    extra = question.get_extra()
    # Update extra data based on type
    if question.question_type == QuestionType.CHOICE:
        if 'options' in data: extra['options'] = data['options']
        if 'correct_answer' in data: extra['correct_answer'] = data['correct_answer']
    elif question.question_type == QuestionType.CODE:
        if 'language' in data: extra['language'] = data['language']
        if 'template' in data: extra['template'] = data['template']
    else:
        if 'correct_answer' in data: extra['correct_answer'] = data['correct_answer']
        
    question.extra_data = json.dumps(extra)
    db.session.commit()
    
    return success(question.to_dict(), '题目更新成功')

@api.route('/question/<int:id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_question_global(id):
    question = Question.query.get_or_404(id)
    # Check if used in any published/ongoing exam
    links = ExamQuestion.query.filter_by(question_id=id).all()
    for link in links:
        if link.exam.status in ['published', 'ongoing', 'ended']:
            return error(f'题目在考试 "{link.exam.title}" 中被使用且考试已发布，无法删除', 400)
            
    db.session.delete(question)
    db.session.commit()
    return success(msg='题目已删除')

@api.route('/question/<int:id>', methods=['GET'])
@jwt_required()
@admin_required
def get_question_detail(id):
    question = Question.query.get_or_404(id)
    return success(question.to_dict())
