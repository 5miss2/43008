from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录再访问此页面'

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)
    
    db.init_app(app)
    login_manager.init_app(app)
    
    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')
    
    from app.livestock import livestock as livestock_blueprint
    app.register_blueprint(livestock_blueprint, url_prefix='/livestock')
    
    from app.breeding import breeding as breeding_blueprint
    app.register_blueprint(breeding_blueprint, url_prefix='/breeding')
    
    from app.vaccination import vaccination as vaccination_blueprint
    app.register_blueprint(vaccination_blueprint, url_prefix='/vaccination')
    
    from app.feeding import feeding as feeding_blueprint
    app.register_blueprint(feeding_blueprint, url_prefix='/feeding')
    
    from app.weight import weight as weight_blueprint
    app.register_blueprint(weight_blueprint, url_prefix='/weight')
    
    from app.alert import alert as alert_blueprint
    app.register_blueprint(alert_blueprint, url_prefix='/alert')
    
    from app.cost import cost as cost_blueprint
    app.register_blueprint(cost_blueprint, url_prefix='/cost')
    
    return app

from app import models

@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))
