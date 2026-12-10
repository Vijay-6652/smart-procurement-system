from flask import Blueprint
department_bp = Blueprint('department', __name__, template_folder='../../templates/department')
from . import routes  # noqa: F401, E402
