"""Application factory for biopunk-artbot."""

from flask import Flask
from app.extensions import db, migrate, login, mail, socketio, cors, jwt


def create_app(config_class=None):
    if config_class is None:
        from config import Config
        config_class = Config

    app = Flask(__name__)
    app.config.from_object(config_class)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login.init_app(app)
    mail.init_app(app)
    cors.init_app(app)
    jwt.init_app(app)

    # SocketIO — use redis if available, fall back to threading
    redis_url = app.config.get('REDIS_URL')
    if redis_url:
        socketio.init_app(app, message_queue=redis_url, async_mode='threading')
    else:
        socketio.init_app(app, async_mode='threading')

    # Blueprints
    from app.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.api import bp as api_bp
    app.register_blueprint(api_bp, url_prefix='/api')

    # Create tables in dev/test (migrations handle prod)
    with app.app_context():
        from app import models  # noqa: F401

    # Message queue for flipdot display (Phase 6)
    from app.jobs import MessageQueue
    app.message_queue = MessageQueue(app)
    app.message_queue.start()

    # Real-time SocketIO events + background device poller (Phase 6)
    from app.realtime import init_realtime
    init_realtime(app)

    # Input modules — voice, gesture, webcam, webhook (Phase 7)
    from app.inputs import init_inputs
    init_inputs(app)

    # OpenClaw AI agent — optional (Phase 7)
    from app.openclaw import init_openclaw
    init_openclaw(app)

    # Timelapse worker (Phase 8)
    from app.timelapse import TimelapseWorker
    app.timelapse_worker = TimelapseWorker(app)

    return app
