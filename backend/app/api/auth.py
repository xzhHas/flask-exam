from flask import request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    current_user as jwt_current_user,
)
from . import api
from .. import db, redis_client
from ..models import User, Role, UserType
from ..email import send_email
import random
import string


def generate_code():
    return "".join(random.choices(string.digits, k=6))


@api.route("/auth/send-code", methods=["POST"])
def send_code():
    data = request.get_json()
    email = data.get("email")
    scene = (data.get("scene") or "").lower()
    if not email:
        return jsonify({"code": 400, "msg": "请输入邮箱"}), 400
    if scene not in ["login", "register"]:
        return jsonify({"code": 400, "msg": "参数错误：缺少场景"}), 400

    if email == "renaiteam@163.com":
        if scene == "login":
            return jsonify({"code": 200, "msg": "请直接使用管理密码登录"})
        else:
            return jsonify({"code": 400, "msg": "该邮箱已注册"}), 400

    exists = User.query.filter_by(email=email).first() is not None
    if scene == "login" and not exists:
        return jsonify({"code": 400, "msg": "用户未找到，请先注册"}), 400
    if scene == "register" and exists:
        return jsonify({"code": 400, "msg": "该邮箱已注册"}), 400

    code = generate_code()
    try:
        redis_client.setex(f"auth_code:{email}", 300, code)
        if scene == "login":
            user = User.query.filter_by(email=email).first()
            send_email(
                email, "登录验证码", "auth/email/code_login", code=code, user=user
            )
        else:
            send_email(email, "注册验证码", "auth/email/code_register", code=code)
        print(f"DEBUG: {email} code is {code}")
        return jsonify({"code": 200, "msg": "验证码已发送"})
    except Exception as e:
        print(e)
        return jsonify({"code": 500, "msg": "发送验证码失败"}), 500


@api.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    code = data.get("code")
    if not email or not code:
        return jsonify({"code": 400, "msg": "请输入邮箱和验证码"}), 400

    if email == "renaiteam@163.com" and code == "renai123":
        try:
            user = User.query.filter_by(email=email).first()
            if not user:
                admin_role = Role.query.filter_by(name="管理员").first()
                # Check if role exists to avoid AttributeError
                if not admin_role:
                    # Try to initialize roles if not exist (Lazy fix for deployment)
                    try:
                        Role.insert_roles()
                        admin_role = Role.query.filter_by(name="管理员").first()
                    except Exception as e:
                        return (
                            jsonify(
                                {"code": 500, "msg": f"数据库角色初始化失败: {str(e)}"}
                            ),
                            500,
                        )

                user = User(
                    email="renaiteam@163.com",
                    username="Admin",
                    status="approved",
                    role=admin_role,
                )
                db.session.add(user)
                db.session.commit()
            elif not user.is_administrator():
                admin_role = Role.query.filter_by(name="管理员").first()
                user.role = admin_role
                user.status = "approved"
                db.session.commit()

            access_token = create_access_token(identity=str(user.id))
            try:
                redis_client.setex(f"user_token:{user.id}", 86400 * 7, access_token)
            except Exception as e:
                current_app.logger.error(f"Redis error during admin login: {e}")
                return jsonify({"code": 500, "msg": f"Redis连接失败: {str(e)}"}), 500

            return _build_login_response(user, access_token)
        except Exception as e:
            current_app.logger.error(f"Admin login failed: {e}")
            import traceback

            traceback.print_exc()
            return jsonify({"code": 500, "msg": f"系统内部错误: {str(e)}"}), 500

    # Normal User Login
    try:
        stored_code = redis_client.get(f"auth_code:{email}")
    except Exception as e:
        print(f"Redis error: {e}")
        return jsonify({"code": 500, "msg": "验证服务异常"}), 500

    if stored_code and stored_code.decode("utf-8") == code:
        user = User.query.filter_by(email=email).first()
        if user:
            if user.status != "approved":
                msg = "账号等待审核中" if user.status == "pending" else "账号已拒绝"
                return jsonify({"code": 403, "msg": msg}), 403
            else:
                redis_client.delete(f"auth_code:{email}")
                print(
                    f"DEBUG: Creating token for user {user.id} (type: {type(str(user.id))})"
                )
                access_token = create_access_token(identity=str(user.id))
                # Store token in Redis for single device login
                redis_client.setex(f"user_token:{user.id}", 86400 * 7, access_token)
                return _build_login_response(user, access_token)
        else:
            return jsonify({"code": 400, "msg": "用户未找到，请先注册"}), 400
    else:
        return jsonify({"code": 400, "msg": "验证码错误或已过期"}), 400


def _build_login_response(user, access_token):
    # Prepare user data
    roles = ["admin"] if user.is_administrator() else ["common"]
    permissions = ["*:*:*"] if user.is_administrator() else ["system:user:view"]
    user_data = user.to_dict()
    user_data["avatar"] = ""

    return jsonify(
        {
            "code": 200,
            "msg": "登录成功",
            "token": access_token,
            "user": user_data,
            "roles": roles,
            "permissions": permissions,
        }
    )


@api.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json()
    email = data.get("email")
    username = data.get("username") or data.get("userName")
    code = data.get("code")

    if not email or not username or not code:
        return jsonify({"code": 400, "msg": "请填写完整信息"}), 400

    # Username: Chinese only, length 2-6, unique
    import re

    if not re.match(r"^[\u4e00-\u9fa5]{2,6}$", username):
        return jsonify({"code": 400, "msg": "用户名须为2-6个汉字"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"code": 400, "msg": "用户名已存在"}), 400

    stored_code = redis_client.get(f"auth_code:{email}")
    if stored_code and stored_code.decode("utf-8") == code:
        if User.query.filter_by(email=email).first():
            return jsonify({"code": 400, "msg": "该邮箱已注册"}), 400

        # Find default user type
        default_type = UserType.query.filter_by(name="默认分组").first()
        if not default_type:
            # Fallback if not initialized
            default_type = UserType(name="默认分组")
            db.session.add(default_type)
            db.session.commit()

        user = User(
            email=email, username=username, status="pending", user_type=default_type
        )  # Wait for approval
        db.session.add(user)
        db.session.commit()
        redis_client.delete(f"auth_code:{email}")
        return jsonify({"code": 200, "msg": "注册成功，请等待审核"})
    else:
        return jsonify({"code": 400, "msg": "验证码无效或已过期"}), 400


@api.route("/auth/logout", methods=["POST"])
@jwt_required()
def logout():
    current_user_id = get_jwt_identity()
    try:
        uid = int(current_user_id)
    except Exception:
        uid = current_user_id

    try:
        redis_client.delete(f"user_token:{uid}")
    except Exception:
        pass

    return jsonify({"code": 200, "msg": "退出成功"})


@api.route("/auth/info", methods=["GET"])
@jwt_required()
def get_info():
    current_user_id = get_jwt_identity()
    try:
        uid = int(current_user_id)
    except Exception:
        uid = current_user_id
    user = User.query.get(uid)
    if not user:
        return jsonify({"code": 404, "msg": "用户不存在"}), 404

    # Simplified info response
    roles = ["admin"] if user.is_administrator() else ["common"]
    permissions = ["*:*:*"] if user.is_administrator() else ["system:user:view"]

    user_data = user.to_dict()
    user_data["avatar"] = ""

    return jsonify(
        {
            "code": 200,
            "msg": "操作成功",
            "user": user_data,
            "roles": roles,
            "permissions": permissions,
        }
    )
