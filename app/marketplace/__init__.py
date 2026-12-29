from flask import Blueprint

marketplace = Blueprint("marketplace", __name__)

from app.marketplace import routes