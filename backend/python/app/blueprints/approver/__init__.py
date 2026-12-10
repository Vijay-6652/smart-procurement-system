from flask import Blueprint
approver_bp = Blueprint('approver', __name__, template_folder='../../templates/approver')
from . import routes  # noqa: F401, E402
