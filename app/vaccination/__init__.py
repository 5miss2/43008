from flask import Blueprint

vaccination = Blueprint('vaccination', __name__)

from app.vaccination import routes
