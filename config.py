"""Application configuration — merged from bioartbot + biopunk-display."""

import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'biopunk-dev-key')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'biopunk.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Redis (SocketIO + job queue)
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

    # MinIO / S3
    MINIO_ENDPOINT = os.environ.get('MINIO_ENDPOINT', 'localhost:9000')
    MINIO_ACCESS_KEY = os.environ.get('MINIO_ACCESS_KEY', 'minioadmin')
    MINIO_SECRET_KEY = os.environ.get('MINIO_SECRET_KEY', 'minioadmin')
    MINIO_BUCKET = os.environ.get('MINIO_BUCKET', 'biopunk')
    MINIO_SECURE = os.environ.get('MINIO_SECURE', 'false').lower() == 'true'

    # JWT (operator auth)
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'biopunk-jwt-dev-key')
    JWT_TOKEN_LOCATION = ['cookies']
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_ACCESS_TOKEN_EXPIRES = 60 * 60 * 2  # 2 hours

    # CORS
    CORS_SUPPORTS_CREDENTIALS = True

    # Mail
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'false').lower() == 'true'
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')

    # Submission limits
    MONTHLY_SUBMISSION_LIMIT = int(os.environ.get('MONTHLY_SUBMISSION_LIMIT', 27))

    # --- Hardware ---

    # Opentrons OT-2
    OPENTRONS_HOST = os.environ.get('OPENTRONS_HOST')
    OPENTRONS_PORT = int(os.environ.get('OPENTRONS_PORT', 31950))

    # Moonraker (Creality + Klipper)
    MOONRAKER_URL = os.environ.get('MOONRAKER_URL', 'http://localhost:7125')

    # Flipdot display
    FLIPDOT_PORT = os.environ.get('FLIPDOT_PORT')  # None = auto-detect
    FLIPDOT_BAUD = int(os.environ.get('FLIPDOT_BAUD', 38400))

    # Pioreactor
    PIOREACTOR_URL = os.environ.get('PIOREACTOR_URL', 'http://pioreactor.local:5000')
    PIOREACTOR_MQTT_HOST = os.environ.get('PIOREACTOR_MQTT_HOST', 'pioreactor.local')
    PIOREACTOR_MQTT_PORT = int(os.environ.get('PIOREACTOR_MQTT_PORT', 1883))

    # OpenFlexure Microscope
    OPENFLEXURE_URL = os.environ.get('OPENFLEXURE_URL', 'http://microscope.local:5000')

    # Camera / Webcam
    WEBCAM_DEVICE = int(os.environ.get('WEBCAM_DEVICE', 0))
    WEBCAM_MOTION_THRESHOLD = int(os.environ.get('WEBCAM_MOTION_THRESHOLD', 5000))
    WEBCAM_GREETING = os.environ.get('WEBCAM_GREETING', 'WELCOME')
    WEBCAM_FAREWELL = os.environ.get('WEBCAM_FAREWELL', 'GOODBYE')
    WEBCAM_COOLDOWN = int(os.environ.get('WEBCAM_COOLDOWN', 30))
    WEBCAM_CHECK_INTERVAL = float(os.environ.get('WEBCAM_CHECK_INTERVAL', 1.0))

    # Voice input (Vosk)
    VOSK_DEVICE = os.environ.get('VOSK_DEVICE')  # None = default audio device
    VOSK_MODEL_PATH = os.environ.get('VOSK_MODEL_PATH', os.path.join(basedir, 'vosk-model'))
    VOSK_SAMPLE_RATE = int(os.environ.get('VOSK_SAMPLE_RATE', 16000))

    # Gesture input (Leap Motion)
    LEAP_WS_URL = os.environ.get('LEAP_WS_URL', 'ws://localhost:6437/v6.json')
    LEAP_COOLDOWN = float(os.environ.get('LEAP_COOLDOWN', 2.0))

    # Webhook
    WEBHOOK_SECRET = os.environ.get('WEBHOOK_SECRET')  # None = accept all

    # OpenClaw AI agent
    ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY')
    OPENCLAW_MODEL = os.environ.get('OPENCLAW_MODEL', 'claude-sonnet-4-6')
    OPENCLAW_ENABLED = os.environ.get('OPENCLAW_ENABLED', 'false').lower() == 'true'
    OPENCLAW_INTERVAL = int(os.environ.get('OPENCLAW_INTERVAL', 300))


class ProductionConfig(Config):
    SECRET_KEY = os.environ.get('SECRET_KEY')  # must be set
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    MINIO_SECURE = True


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    WTF_CSRF_ENABLED = False
    FLIPDOT_PORT = None
