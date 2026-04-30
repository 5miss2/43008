from flask import Blueprint

alert = Blueprint('alert', __name__)

from app.alert import routes
