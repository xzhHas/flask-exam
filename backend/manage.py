import os
import sys
from app import create_app, db
from app.models import User, Role, Permission, UserType
from flask_migrate import Migrate,upgrade
from config import load_yaml_config

yaml_conf = load_yaml_config()
config_name = yaml_conf.get('FLASK_CONFIG', 'default')

app = create_app(config_name)
migrate = Migrate(app, db)

@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=User, Role=Role, Permission=Permission, UserType=UserType)

# 本地需要执行这个命令加载唯一管理员账号密码，docker环境自动加载
@app.cli.command()
def deploy():
    if "sqlite" in app.config["SQLALCHEMY_DATABASE_URI"]:
        try:
            db_path = app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
            # 处理潜在的绝对路径或额外的斜线
            if db_path.startswith("/"):
                db_dir = os.path.dirname(db_path)
            else:
                db_dir = os.path.dirname(os.path.join(os.getcwd(), db_path))
            # 如果目录不存在，则创建该目录
            if not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)
                print(f"Created data directory: {db_dir}")
        except Exception as e:
            print(f"Warning: Could not create data directory: {e}")
    # migrate database to latest revision
    upgrade()
    Role.insert_roles()
    UserType.insert_default_types()
    # 管理员账号
    admin_email = app.config["FLASKY_ADMIN"]
    if admin_email:
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin_role = Role.query.filter_by(name="管理员").first()
            admin = User(
                email=admin_email, username="admin", status="approved", role=admin_role
            )
            db.session.add(admin)
            db.session.commit()


if __name__ == "__main__":
    app.run()
