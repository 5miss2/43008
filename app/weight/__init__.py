from flask import Blueprint

weight = Blueprint('weight', __name__)

from app.weight import routes
