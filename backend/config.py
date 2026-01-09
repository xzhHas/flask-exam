import os
import yaml

basedir = os.path.abspath(os.path.dirname(__file__))


def load_yaml_config():
    docker_config = "/app/config.yaml"
    if os.path.exists(docker_config):
        with open(docker_config, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    local_config = os.path.join(basedir, "configs", "dev.yaml")
    if os.path.exists(local_config):
        with open(local_config, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


yaml_config = load_yaml_config()


class Config:
    SECRET_KEY = yaml_config.get("SECRET_KEY") or os.environ.get("SECRET_KEY")
    SQLALCHEMY_RECORD_QUERIES = True
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FLASKY_ADMIN = yaml_config.get("FLASKY_ADMIN") or os.environ.get("FLASKY_ADMIN")
    FLASKY_ADMIN_PASSWORD = yaml_config.get("FLASKY_ADMIN_PASSWORD") or os.environ.get(
        "FLASKY_ADMIN_PASSWORD"
    )

    # 前端URL
    FRONTEND_URL = yaml_config.get("FRONTEND_URL") or os.environ.get("FRONTEND_URL")

    # 邮箱配置
    MAIL_SERVER = yaml_config.get("MAIL_SERVER") or os.environ.get(
        "MAIL_SERVER", "smtp.163.com"
    )
    MAIL_PORT = yaml_config.get("MAIL_PORT") or int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = (
        yaml_config.get("MAIL_USE_TLS")
        if yaml_config.get("MAIL_USE_TLS") is not None
        else (os.environ.get("MAIL_USE_TLS", "true").lower() in ["true", "on", "1"])
    )
    MAIL_USE_SSL = (
        yaml_config.get("MAIL_USE_SSL")
        if yaml_config.get("MAIL_USE_SSL") is not None
        else (os.environ.get("MAIL_USE_SSL", "false").lower() in ["true", "on", "1"])
    )
    MAIL_USERNAME = yaml_config.get("MAIL_USERNAME") or os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = yaml_config.get("MAIL_PASSWORD") or os.environ.get("MAIL_PASSWORD")
    FLASKY_MAIL_SUBJECT_PREFIX = "[仁爱社团在线考试系统]"
    FLASKY_MAIL_SENDER = yaml_config.get("FLASKY_MAIL_SENDER") or os.environ.get(
        "FLASKY_MAIL_SENDER"
    )

    # Redis
    REDIS_URL = yaml_config.get("REDIS_URL") or os.environ.get("REDIS_URL")

    # JWT Settings
    JWT_SECRET_KEY = yaml_config.get("JWT_SECRET_KEY") or os.environ.get(
        "JWT_SECRET_KEY"
    )
    JWT_ACCESS_TOKEN_EXPIRES = 3600 * 24

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = (
        yaml_config.get("SQLALCHEMY_DATABASE_URI")
        or os.environ.get("DEV_DATABASE_URL")
        or "sqlite:///" + os.path.join(basedir, "data", "data-dev.sqlite")
    )


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = (
        yaml_config.get("SQLALCHEMY_DATABASE_URI")
        or os.environ.get("DATABASE_URL")
        or "sqlite:///" + os.path.join(basedir, "data", "data.sqlite")
    )
    FRONTEND_URL = yaml_config.get("FRONTEND_URL") or "https://xx.xx.com"


config = {
    "development": DevelopmentConfig,
    "default": DevelopmentConfig,
    "production": ProductionConfig,
}
