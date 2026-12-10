from flask import Blueprint
supplier_portal_bp = Blueprint('supplier_portal', __name__, template_folder='../../templates/supplier')
from . import routes  # noqa: F401, E402
