"""Flask extensions — instantiated here, initialized in create_app()."""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_mail import Mail
from flask_socketio import SocketIO
from flask_cors import CORS
from flask_jwt_extended import JWTManager

db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
socketio = SocketIO()
cors = CORS()
jwt = JWTManager()

login = LoginManager()
login.login_view = 'main.login'
login.login_message_category = 'info'


@login.user_loader
def load_user(id):
    from app.models import Operator
    return db.session.get(Operator, int(id))
