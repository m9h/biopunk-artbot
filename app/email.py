"""Email notifications for bioart submissions and completions."""

import os

from flask import render_template
from flask_mail import Message as MailMessage

from app.extensions import mail


def send_submission_confirmation(app, artpiece, user_email):
    """Send 'your art was submitted' email.

    Args:
        app: Flask application instance.
        artpiece: Artpiece model instance.
        user_email: Recipient email address.
    """
    with app.app_context():
        try:
            msg = MailMessage(
                subject=f'BiopunkLab: "{artpiece.title}" submitted!',
                sender=app.config.get('MAIL_DEFAULT_SENDER'),
                recipients=[user_email],
            )
            msg.html = render_template(
                'email/confirmation.html', artpiece=artpiece,
            )
            mail.send(msg)
        except Exception as e:
            app.logger.error(f'Email send failed: {e}')


def send_completion_notification(app, artpiece_or_job, user_email, gif_path=None):
    """Send completion email with optional timelapse GIF attachment.

    Args:
        app: Flask application instance.
        artpiece_or_job: Artpiece or BioprintJob model instance.
        user_email: Recipient email address.
        gif_path: Optional path to timelapse GIF to attach.
    """
    with app.app_context():
        try:
            msg = MailMessage(
                subject='BiopunkLab: Your artwork is ready!',
                sender=app.config.get('MAIL_DEFAULT_SENDER'),
                recipients=[user_email],
            )
            msg.html = render_template(
                'email/completion.html', item=artpiece_or_job,
            )
            if gif_path and os.path.exists(gif_path):
                with open(gif_path, 'rb') as f:
                    msg.attach('timelapse.gif', 'image/gif', f.read())
            mail.send(msg)
        except Exception as e:
            app.logger.error(f'Email send failed: {e}')
