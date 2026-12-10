"""
Audit log utility — records significant system events.
"""
from datetime import datetime, timezone
from flask import request
from flask_login import current_user
from app.extensions import db


def log_action(action, entity=None, entity_id=None, before=None, after=None, description=None, user=None):
    """
    Write an audit log entry.

    :param action: Short action string e.g. 'LOGIN', 'APPROVE_PR', 'CREATE_PO'
    :param entity: Model name e.g. 'Requisition'
    :param entity_id: PK of the affected record
    :param before: Dict/string of values before change
    :param after: Dict/string of values after change
    :param description: Human-readable description
    :param user: Override user (defaults to current_user)
    """
    from app.models import AuditLog

    uid = None
    if user:
        uid = user.id
    elif current_user and current_user.is_authenticated:
        uid = current_user.id

    ip = None
    try:
        ip = request.remote_addr
    except RuntimeError:
        pass  # Outside request context

    entry = AuditLog(
        user_id=uid,
        action=action,
        entity=entity,
        entity_id=entity_id,
        ip_address=ip,
        before_value=str(before) if before else None,
        after_value=str(after) if after else None,
        description=description,
        timestamp=datetime.now(timezone.utc)
    )
    db.session.add(entry)
    # Do NOT commit here — caller controls the transaction
