"""
Workflow engine — handles PR approval routing and notifications.
"""
from datetime import datetime, timezone, timedelta
from app.extensions import db
from app.models import (
    Approval, ApprovalRule, ApprovalStatus, PRStatus,
    Notification, Requisition, Role
)


def get_approval_chain(requisition):
    """
    Returns ordered list of ApprovalRule objects that apply to a requisition
    based on its total_amount and department.
    """
    amount = requisition.total_amount
    dept_id = requisition.department_id

    # Department-specific rules first, then global rules
    rules = ApprovalRule.query.filter(
        ApprovalRule.is_active == True,
        ApprovalRule.min_amount <= amount,
        db.or_(ApprovalRule.max_amount == None, ApprovalRule.max_amount >= amount),
        db.or_(ApprovalRule.department_id == dept_id, ApprovalRule.department_id == None)
    ).order_by(ApprovalRule.level).all()

    # Deduplicate by level (prefer dept-specific)
    seen_levels = {}
    for rule in rules:
        if rule.level not in seen_levels or rule.department_id is not None:
            seen_levels[rule.level] = rule

    return [seen_levels[l] for l in sorted(seen_levels)]


def create_approval_chain(requisition):
    """
    Creates Approval records for a newly submitted requisition.
    Returns list of created Approval objects.
    """
    chain = get_approval_chain(requisition)
    approvals = []
    due = datetime.now(timezone.utc) + timedelta(days=3)

    for rule in chain:
        approval = Approval(
            requisition_id=requisition.id,
            approver_id=rule.approver_user_id,
            level=rule.level,
            approver_role=rule.approver_role,
            status=ApprovalStatus.PENDING if rule.level == 1 else 'Waiting',
            due_date=due
        )
        db.session.add(approval)
        approvals.append(approval)

    if not approvals:
        # Auto-approve if no rules match
        requisition.status = PRStatus.APPROVED
    else:
        requisition.status = PRStatus.PENDING
        requisition.current_approval_level = 1

    return approvals


def process_approval_action(approval, action, comments, actor):
    """
    Process an approver's action on an approval record.

    :param approval: Approval object
    :param action: 'approve' | 'reject' | 'send_back'
    :param comments: string
    :param actor: User performing the action
    """
    requisition = approval.requisition
    now = datetime.now(timezone.utc)

    approval.acted_at = now
    approval.comments = comments

    if action == 'approve':
        approval.status = ApprovalStatus.APPROVED
        approval.approver_id = actor.id

        # Check if there are more levels
        next_level = approval.level + 1
        next_approval = Approval.query.filter_by(
            requisition_id=requisition.id,
            level=next_level
        ).first()

        if next_approval:
            next_approval.status = ApprovalStatus.PENDING
            requisition.current_approval_level = next_level
            # Notify next approver
            if next_approval.approver_id:
                _notify(
                    next_approval.approver_id,
                    f"PR {requisition.pr_number} requires your approval (Level {next_level})",
                    f"/approver/inbox",
                    'bi-check-circle'
                )
        else:
            # All levels approved
            requisition.status = PRStatus.APPROVED
            _notify(
                requisition.requester_id,
                f"Your PR {requisition.pr_number} has been fully approved!",
                f"/department/pr/{requisition.id}",
                'bi-check-circle-fill'
            )

    elif action == 'reject':
        approval.status = ApprovalStatus.REJECTED
        approval.approver_id = actor.id
        requisition.status = PRStatus.REJECTED
        requisition.rejection_reason = comments
        # Cancel remaining pending approvals
        for a in requisition.approvals:
            if a.status in ('Pending', 'Waiting') and a.id != approval.id:
                a.status = 'Cancelled'
        _notify(
            requisition.requester_id,
            f"Your PR {requisition.pr_number} was rejected by {actor.full_name}.",
            f"/department/pr/{requisition.id}",
            'bi-x-circle-fill'
        )

    elif action == 'send_back':
        approval.status = ApprovalStatus.SENT_BACK
        approval.approver_id = actor.id
        requisition.status = PRStatus.DRAFT
        requisition.current_approval_level = 0
        # Reset all approval statuses
        for a in requisition.approvals:
            a.status = ApprovalStatus.PENDING if a.level == 1 else 'Waiting'
            a.acted_at = None
        _notify(
            requisition.requester_id,
            f"Your PR {requisition.pr_number} was sent back for revision by {actor.full_name}.",
            f"/department/pr/{requisition.id}",
            'bi-arrow-return-left'
        )


def _notify(user_id, message, link, icon='bi-bell'):
    """Helper to create a notification."""
    n = Notification(
        user_id=user_id,
        message=message,
        link=link,
        icon=icon
    )
    db.session.add(n)
