from functools import wraps
from flask import jsonify
from flask_jwt_extended import current_user
from .models import Permission


def permission_required(permission):
    """
    Check if user has permission.
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user or not current_user.can(permission):
                return jsonify({"code": 403, "msg": "Permission denied"}), 403
            return f(*args, **kwargs)

        return decorated_function

    return decorator


def admin_required(f):
    """
    检查用户是否具有管理员权限的装饰器
    """
    return permission_required(Permission.ADMINISTER)(f)
