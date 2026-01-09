from threading import Thread
from flask import current_app, render_template
from flask_mail import Message
from . import mail
from .utils import TimeUtil


def send_async_email(app, msg):
    """
    异步发送邮件。
    """
    with app.app_context():
        mail.send(msg)


def send_email(to, subject, template, **kwargs):
    """
    发送邮件的主函数。
    :param to: 收件人邮箱
    :param subject: 邮件主题
    :param template: 邮件模板路径（不含扩展名）
    :param kwargs: 传递给模板的参数
    """
    app = current_app._get_current_object()
    msg = Message(
        app.config["FLASKY_MAIL_SUBJECT_PREFIX"] + " " + subject,
        sender=app.config["FLASKY_MAIL_SENDER"],
        recipients=[to],
    )
    kwargs = dict(kwargs or {})
    kwargs.setdefault("send_time", TimeUtil.now_str())
    msg.html = render_template(template + ".html", **kwargs)
    thr = Thread(target=send_async_email, args=[app, msg])
    thr.start()
    return thr
