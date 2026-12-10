"""
Approver blueprint routes — inbox, approve/reject, workflow monitoring.
"""
from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Requisition, Approval, PRStatus, ApprovalStatus, Role,
    PurchaseOrder, Department
)
from app.utils.decorators import role_required
from app.utils.audit import log_action
from app.utils.workflow import process_approval_action
from . import approver_bp


@approver_bp.route('/dashboard')
@login_required
@role_required(Role.APPROVER)
def dashboard():
    # Approvals assigned to this user that are currently pending
    pending_approvals = Approval.query.filter_by(
        approver_id=current_user.id,
        status=ApprovalStatus.PENDING
    ).order_by(Approval.created_at).all()

    # Stats
    approved_this_month = Approval.query.filter_by(
        approver_id=current_user.id,
        status=ApprovalStatus.APPROVED
    ).filter(
        func.strftime('%Y-%m', Approval.acted_at) == datetime.now().strftime('%Y-%m')
    ).count()

    rejected_this_month = Approval.query.filter_by(
        approver_id=current_user.id,
        status=ApprovalStatus.REJECTED
    ).filter(
        func.strftime('%Y-%m', Approval.acted_at) == datetime.now().strftime('%Y-%m')
    ).count()

    # Average turnaround (hours)
    acted = Approval.query.filter(
        Approval.approver_id == current_user.id,
        Approval.status.in_([ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]),
        Approval.acted_at != None
    ).all()
    if acted:
        turnarounds = []
        for a in acted:
            if a.acted_at and a.created_at:
                delta = (a.acted_at - a.created_at).total_seconds() / 3600
                turnarounds.append(delta)
        avg_turnaround = round(sum(turnarounds) / len(turnarounds), 1) if turnarounds else 0
    else:
        avg_turnaround = 0

    return render_template('approver/dashboard.html',
                           pending_approvals=pending_approvals,
                           approved_this_month=approved_this_month,
                           rejected_this_month=rejected_this_month,
                           avg_turnaround=avg_turnaround)


@approver_bp.route('/inbox')
@login_required
@role_required(Role.APPROVER)
def inbox():
    pending = Approval.query.filter_by(
        approver_id=current_user.id,
        status=ApprovalStatus.PENDING
    ).order_by(Approval.created_at).all()
    return render_template('approver/inbox.html', pending_approvals=pending)


@approver_bp.route('/approval/<int:approval_id>', methods=['GET', 'POST'])
@login_required
@role_required(Role.APPROVER)
def review_approval(approval_id):
    approval = db.get_or_404(Approval, approval_id)

    # Ensure this approver is assigned
    if approval.approver_id != current_user.id:
        abort(403)
    if approval.status != ApprovalStatus.PENDING:
        flash('This approval has already been acted on.', 'info')
        return redirect(url_for('approver.inbox'))

    if request.method == 'POST':
        action = request.form.get('action')  # approve, reject, send_back
        comments = request.form.get('comments', '').strip()

        if action not in ['approve', 'reject', 'send_back']:
            flash('Invalid action.', 'danger')
            return redirect(url_for('approver.review_approval', approval_id=approval_id))

        process_approval_action(approval, action, comments, current_user)
        log_action(f'APPROVAL_{action.upper()}', 'Approval', approval_id,
                   description=f'{current_user.full_name} {action}d PR {approval.requisition.pr_number}')
        db.session.commit()

        flash(f'PR {approval.requisition.pr_number} {action}d successfully.', 'success')
        return redirect(url_for('approver.inbox'))

    return render_template('approver/review_approval.html', approval=approval)


@approver_bp.route('/history')
@login_required
@role_required(Role.APPROVER)
def history():
    acted = Approval.query.filter(
        Approval.approver_id == current_user.id,
        Approval.status.in_([ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.SENT_BACK])
    ).order_by(Approval.acted_at.desc()).all()
    return render_template('approver/history.html', approvals=acted)
