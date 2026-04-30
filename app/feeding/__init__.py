from flask import Blueprint

feeding = Blueprint('feeding', __name__)

from app.feeding import routes
