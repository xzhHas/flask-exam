import json
from flask import current_app
from flask_login import UserMixin
from . import db, login_manager
from .utils import TimeUtil


class Permission:
    TAKE_EXAM = 0x01
    VIEW_HISTORY = 0x02
    CREATE_EXAM = 0x04
    GRADE_EXAM = 0x08
    ADMINISTER = 0x80


class UserType(db.Model):
    __tablename__ = "user_types"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, index=True)
    users = db.relationship(
        "User",
        backref="user_type",
        lazy="dynamic",
        primaryjoin="UserType.id==User.user_type_id",
        foreign_keys="User.user_type_id",
    )

    @staticmethod
    def insert_default_types():
        types = ["默认分组"]
        for t in types:
            if not UserType.query.filter_by(name=t).first():
                db.session.add(UserType(name=t))
        db.session.commit()

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
        }


# 关联表：考试 - 用户类型
exam_user_types = db.Table(
    "exam_user_types",
    db.Column("exam_id", db.Integer, db.ForeignKey("exams.id"), primary_key=True),
    db.Column(
        "user_type_id", db.Integer, db.ForeignKey("user_types.id"), primary_key=True
    ),
)


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True)
    default = db.Column(db.Boolean, default=False, index=True)
    permissions = db.Column(db.Integer)
    users = db.relationship(
        "User",
        backref="role",
        lazy="dynamic",
        foreign_keys="User.role_id",
        primaryjoin="Role.id==User.role_id",
    )

    @staticmethod
    def insert_roles():
        roles = {
            "用户": (Permission.TAKE_EXAM | Permission.VIEW_HISTORY, True),
            "管理员": (0xFF, False),
        }
        for r in roles:
            role = Role.query.filter_by(name=r).first()
            if role is None:
                role = Role(name=r)
            role.permissions = roles[r][0]
            role.default = roles[r][1]
            db.session.add(role)
        db.session.commit()

    def __repr__(self):
        return "<Role %r>" % self.name


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(64), unique=True, index=True)
    username = db.Column(db.String(64), index=True)
    role_id = db.Column(db.Integer)
    user_type_id = db.Column(db.Integer)
    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime(), default=TimeUtil.now)
    submissions = db.relationship(
        "Submission",
        backref="student",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="Submission.user_id",
        primaryjoin="User.id==Submission.user_id",
    )

    def __init__(self, **kwargs):
        super(User, self).__init__(**kwargs)
        if self.role is None:
            if self.email == current_app.config["FLASKY_ADMIN"]:
                self.role = Role.query.filter_by(permissions=0xFF).first()
                self.status = "approved"
            if self.role is None:
                self.role = Role.query.filter_by(default=True).first()
        if self.user_type_id is None:
            pass

    def can(self, permissions):
        return (
            self.role is not None
            and (self.role.permissions & permissions) == permissions
        )

    def is_administrator(self):
        return self.can(Permission.ADMINISTER)

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.id,
            "email": self.email,
            "userName": self.username,
            "role": self.role.name if self.role else None,
            "userType": self.user_type.name if self.user_type else None,
            "userTypeId": self.user_type_id,
            "status": self.status,  # pending, approved, rejected
            "createTime": TimeUtil.format(self.created_at),
        }

    def __repr__(self):
        return "<User %r>" % self.email


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class QuestionType:
    CHOICE = "choice"
    ESSAY = "essay"
    CODE = "code"


class Question(db.Model):
    __tablename__ = "questions"
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text)
    question_type = db.Column(db.String(20))  # choice, essay, code
    points = db.Column(db.Integer, default=10)
    extra_data = db.Column(db.Text)  # JSON: options, test_cases
    created_at = db.Column(db.DateTime(), default=TimeUtil.now)
    exams = db.relationship(
        "ExamQuestion",
        back_populates="question",
        cascade="all, delete-orphan",
        primaryjoin="Question.id==ExamQuestion.question_id",
        foreign_keys="ExamQuestion.question_id",
    )

    def get_extra(self):
        try:
            return json.loads(self.extra_data) if self.extra_data else {}
        except:
            return {}

    def set_extra(self, data):
        self.extra_data = json.dumps(data)

    def to_dict(self):
        return {
            "id": self.id,
            "content": self.content,
            "question_type": self.question_type,
            "points": self.points,
            "extra_data": self.get_extra(),
            "created_at": TimeUtil.format(self.created_at),
        }


class Exam(db.Model):
    __tablename__ = "exams"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128))
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, default=60)
    start_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="draft")
    created_by = db.Column(db.Integer)
    created_at = db.Column(db.DateTime(), default=TimeUtil.now)
    settings = db.Column(db.Text, default="{}")
    allowed_user_types = db.relationship(
        "UserType",
        secondary=exam_user_types,
        lazy="subquery",
        backref=db.backref("exams", lazy=True),
        primaryjoin="Exam.id==exam_user_types.c.exam_id",
        secondaryjoin="UserType.id==exam_user_types.c.user_type_id",
    )

    questions = db.relationship(
        "ExamQuestion",
        back_populates="exam",
        cascade="all, delete-orphan",
        primaryjoin="Exam.id==ExamQuestion.exam_id",
        foreign_keys="ExamQuestion.exam_id",
    )
    submissions = db.relationship(
        "Submission",
        backref="exam",
        lazy="dynamic",
        foreign_keys="Submission.exam_id",
        primaryjoin="Exam.id==Submission.exam_id",
    )

    def get_settings(self):
        try:
            return json.loads(self.settings) if self.settings else {}
        except:
            return {}

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "duration_minutes": self.duration_minutes,
            "start_time": TimeUtil.format(self.start_time),
            "status": self.status,
            "allowed_user_types": [ut.id for ut in self.allowed_user_types],
            "allowed_user_type_names": [ut.name for ut in self.allowed_user_types],
            "created_by": self.created_by,
            "created_at": TimeUtil.format(self.created_at),
            "settings": self.get_settings(),
        }


class ExamQuestion(db.Model):
    __tablename__ = "exam_questions"
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), primary_key=True)
    order = db.Column(db.Integer, default=0)
    score = db.Column(db.Integer)

    exam = db.relationship(
        "Exam",
        back_populates="questions",
        primaryjoin="Exam.id==ExamQuestion.exam_id",
        foreign_keys="ExamQuestion.exam_id",
    )
    question = db.relationship(
        "Question",
        back_populates="exams",
        primaryjoin="Question.id==ExamQuestion.question_id",
        foreign_keys="ExamQuestion.question_id",
    )


class Submission(db.Model):
    __tablename__ = "submissions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    exam_id = db.Column(db.Integer)
    start_time = db.Column(db.DateTime, default=TimeUtil.now)
    submit_time = db.Column(db.DateTime)
    total_score = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default="pending")
    admin_feedback = db.Column(db.Text)
    answers = db.relationship(
        "SubmissionAnswer",
        backref="submission",
        lazy="dynamic",
        cascade="all, delete-orphan",
        foreign_keys="SubmissionAnswer.submission_id",
        primaryjoin="Submission.id==SubmissionAnswer.submission_id",
    )

    def to_dict(self, include_answers=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "exam_id": self.exam_id,
            "start_time": TimeUtil.format(self.start_time),
            "submit_time": TimeUtil.format(self.submit_time),
            "total_score": self.total_score,
            "status": self.status,
            "admin_feedback": self.admin_feedback,
            "student_name": self.student.username if self.student else None,
            "exam_title": self.exam.title if self.exam else None,
        }
        if include_answers:
            data["answers"] = [ans.to_dict() for ans in self.answers]
        return data


class SubmissionAnswer(db.Model):
    __tablename__ = "submission_answers"
    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer)
    question_id = db.Column(db.Integer)
    content = db.Column(db.Text)
    score = db.Column(db.Float, default=0.0)
    comment = db.Column(db.Text)
    question = db.relationship(
        "Question",
        foreign_keys="SubmissionAnswer.question_id",
        primaryjoin="Question.id==SubmissionAnswer.question_id",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "submission_id": self.submission_id,
            "question_id": self.question_id,
            "content": self.content,
            "score": self.score,
            "comment": self.comment,
            "question": self.question.to_dict() if self.question else None,
        }
