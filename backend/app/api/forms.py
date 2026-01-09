from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, BooleanField, SelectField, IntegerField, SubmitField, DateTimeLocalField
from wtforms.validators import DataRequired, Length, Optional
from ..models import QuestionType

class ExamForm(FlaskForm):
    title = StringField('标题', validators=[DataRequired(), Length(1, 128)])
    description = TextAreaField('描述')
    
    duration_minutes = SelectField('考试时长', choices=[(i, f'{i} 分钟') for i in range(0, 101, 10)], coerce=int, validators=[DataRequired()])
    
    start_time = DateTimeLocalField('开始时间', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    end_time = DateTimeLocalField('结束时间', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    
    is_published = BooleanField('立即发布')
    
    # Anti-cheat
    fullscreen_required = BooleanField('强制全屏')
    max_tab_switches = SelectField('切屏限制', choices=[(0, '不限制')] + [(i, f'允许 {i} 次') for i in range(1, 11)], coerce=int, default=3)
    no_copy_paste = BooleanField('禁止复制粘贴')
    
    submit = SubmitField('保存考试')

class QuestionForm(FlaskForm):
    question_type = SelectField('题目类型', choices=[
        (QuestionType.CHOICE, '选择题'),
        (QuestionType.ESSAY, '简答题'),
        (QuestionType.CODE, '编程题')
    ], validators=[DataRequired()])
    
    content = TextAreaField('题目内容', validators=[DataRequired()], render_kw={"rows": 3, "placeholder": "请输入题目描述"})
    points = IntegerField('分值', validators=[DataRequired()], default=10)
    
    # Choice Questions
    option_a = StringField('选项 A', validators=[Optional()])
    option_b = StringField('选项 B', validators=[Optional()])
    option_c = StringField('选项 C', validators=[Optional()])
    option_d = StringField('选项 D', validators=[Optional()])
    answer_choice = SelectField('正确选项', choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')], validators=[Optional()])
    
    # Fill/Essay Questions
    answer_text = TextAreaField('参考答案', validators=[Optional()], render_kw={"rows": 3})
    
    # Code Questions
    language = SelectField('编程语言', choices=[('python', 'Python'), ('c', 'C'), ('cpp', 'C++')], validators=[Optional()])
    
    submit = SubmitField('保存题目')

class GradeForm(FlaskForm):
    score = IntegerField('得分', validators=[DataRequired()])
    comment = TextAreaField('评语')
    submit = SubmitField('提交评分')
