from flask import Blueprint

cost = Blueprint('cost', __name__)

from app.cost import routes
