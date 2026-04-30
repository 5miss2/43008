from flask import Blueprint

livestock = Blueprint('livestock', __name__)

from app.livestock import routes
