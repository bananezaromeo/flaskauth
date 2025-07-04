from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from os import path
import os
from flask_login import LoginManager

db = SQLAlchemy()
migrate = None
DB_NAME = 'database.db'

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'hjshjhdja kjshkjdhjs'
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_NAME}'

    db.init_app(app)
    global migrate
    migrate = Migrate(app, db)

    from .view import view
    from .auth import auth
    app.register_blueprint(view)
    app.register_blueprint(auth, url_prefix='/')

    from .model import User, Notes

    create_database(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.query.get(int(user_id))
        except (ValueError, TypeError):
            return None

    return app

def create_database(app):
    if not os.path.exists('websites/' + DB_NAME):
        with app.app_context():
            db.create_all()
        print('Created Database!')
