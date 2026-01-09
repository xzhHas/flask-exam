from flask import Blueprint

api = Blueprint('api', __name__)

from . import auth, system, exam, common, question
