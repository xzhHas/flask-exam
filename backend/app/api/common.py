from flask import request, jsonify, current_app
from flask_jwt_extended import jwt_required
from . import api
from .utils import success, error
from ..models import Exam
from werkzeug.utils import secure_filename
import os

@api.route('/index', methods=['GET'])
@jwt_required(optional=True)
def index():
    # If user is admin, frontend handles redirect/view
    exams = Exam.query.filter(Exam.status.in_(['published', 'ongoing'])).order_by(Exam.created_at.desc()).all()
    return success([e.to_dict() for e in exams])
