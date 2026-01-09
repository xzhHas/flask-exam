from flask import Flask, request, jsonify
import threading
import time
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import config
from .utils import RedisWrapper
from .models import User
from .api import api as api_blueprint


bootstrap = Bootstrap5()
db = SQLAlchemy()
mail = Mail()
jwt = JWTManager()
cors = CORS()
redis_client = RedisWrapper()
login_manager = LoginManager()
login_manager.session_protection = "strong"
login_manager.login_view = "auth.login"


def create_app(config_name):
    global redis_client
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)
    bootstrap.init_app(app)
    db.init_app(app)
    mail.init_app(app)
    login_manager.init_app(app)
    jwt.init_app(app)
    cors.init_app(app)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data.get("sub")
        try:
            uid = int(identity)
        except Exception:
            uid = identity
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                stored_token = redis_client.get(f"user_token:{uid}")
                if stored_token:
                    if isinstance(stored_token, bytes):
                        stored_token = stored_token.decode()
                    if stored_token != token:
                        return None
            except Exception:
                pass

        return User.query.get(uid)

    @jwt.user_lookup_error_loader
    def user_lookup_error(_jwt_header, jwt_data):
        return (
            jsonify({"code": 401, "msg": "您的账号已在其他设备登录，您已被强制下线"}),
            401,
        )

    redis_client.init_app(app)
    # 蓝图注册
    app.register_blueprint(api_blueprint)

    def _start_scheduler():
        if not app.config.get("ENABLE_SCHEDULER", True):
            return

        def run():
            while True:
                try:
                    with app.app_context():
                        acquired = False
                        try:
                            if not redis_client.get("scheduler:lock"):
                                redis_client.setex("scheduler:lock", 50, "1")
                                acquired = True
                        except Exception:
                            acquired = True
                        if acquired:
                            from .api import exam as exam_module

                            exam_module.scheduler_tick()
                    time.sleep(60)
                except Exception:
                    time.sleep(5)

        t = threading.Thread(target=run, daemon=True)
        t.start()

    _start_scheduler()

    return app
