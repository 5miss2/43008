from flask import Blueprint

breeding = Blueprint('breeding', __name__)

from app.breeding import routes
