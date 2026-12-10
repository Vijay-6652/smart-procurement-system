"""
Department User (Requester) blueprint routes.
"""
from datetime import datetime, timezone, date
from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Requisition, RequisitionItem, Category, Supplier,
    Department, PRStatus, SupplierStatus, Role, Approval, ApprovalStatus
)
from app.utils.decorators import role_required
from app.utils.audit import log_action
from app.utils.workflow import create_approval_chain
from . import department_bp


def _pr_number():
    """Generate unique PR number, safe against gaps."""
    year = datetime.now().year
    prefix = f'PR-{year}-'
    # Get the max numeric suffix to avoid collisions
    existing = Requisition.query.filter(
        Requisition.pr_number.like(f'{prefix}%')
    ).with_entities(Requisition.pr_number).all()
    max_num = 0
    for (pn,) in existing:
        try:
            max_num = max(max_num, int(pn[len(prefix):]))
        except (ValueError, IndexError):
            pass
    return f'{prefix}{max_num + 1:04d}'


@department_bp.route('/dashboard')
@login_required
@role_required(Role.DEPARTMENT_USER)
def dashboard():
    my_prs = Requisition.query.filter_by(requester_id=current_user.id)\
                              .order_by(Requisition.created_at.desc()).limit(10).all()
    status_counts = {}
    for s in [PRStatus.DRAFT, PRStatus.PENDING, PRStatus.APPROVED, PRStatus.REJECTED, PRStatus.ORDERED]:
        status_counts[s] = Requisition.query.filter_by(requester_id=current_user.id, status=s).count()

    dept = current_user.department
    budget_info = None
    if dept:
        budget_info = {
            'budget': dept.budget,
            'used': dept.used_budget,
            'remaining': dept.remaining_budget,
            'pct': dept.budget_utilization_pct
        }
    return render_template('department/dashboard.html',
                           my_prs=my_prs,
                           status_counts=status_counts,
                           budget_info=budget_info)


@department_bp.route('/pr/create', methods=['GET', 'POST'])
@login_required
@role_required(Role.DEPARTMENT_USER)
def create_pr():
    categories = Category.query.filter_by(is_active=True).all()
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()

    if request.method == 'POST':
        action = request.form.get('action', 'draft')  # 'draft' or 'submit'

        required_by_str = request.form.get('required_by', '')
        required_by = None
        if required_by_str:
            try:
                required_by = datetime.strptime(required_by_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        pr = Requisition(
            pr_number=_pr_number(),
            department_id=current_user.department_id,
            requester_id=current_user.id,
            status=PRStatus.DRAFT,
            urgency=request.form.get('urgency', 'Normal'),
            notes=request.form.get('notes', '').strip(),
            required_by=required_by
        )
        db.session.add(pr)
        db.session.flush()

        # Parse line items
        item_names = request.form.getlist('item_name[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        units = request.form.getlist('unit[]')
        cat_ids = request.form.getlist('category_id[]')
        justifications = request.form.getlist('justification[]')
        supp_ids = request.form.getlist('preferred_supplier_id[]')

        for i, name in enumerate(item_names):
            if not name.strip():
                continue
            item = RequisitionItem(
                requisition_id=pr.id,
                item_name=name.strip(),
                quantity=float(quantities[i]) if i < len(quantities) else 1,
                unit_price=float(unit_prices[i]) if i < len(unit_prices) else 0,
                unit=units[i] if i < len(units) else 'Units',
                justification=justifications[i].strip() if i < len(justifications) else '',
            )
            if i < len(cat_ids) and cat_ids[i]:
                item.category_id = int(cat_ids[i])
            if i < len(supp_ids) and supp_ids[i]:
                item.preferred_supplier_id = int(supp_ids[i])
            db.session.add(item)

        pr.recalculate_total()

        if action == 'submit':
            if not pr.items:
                flash('Add at least one line item before submitting.', 'danger')
                db.session.rollback()
                return redirect(url_for('department.create_pr'))
            pr.submitted_at = datetime.now(timezone.utc)
            create_approval_chain(pr)
            log_action('SUBMIT_PR', 'Requisition', pr.id,
                       after={'pr_number': pr.pr_number, 'amount': pr.total_amount})
        else:
            log_action('CREATE_PR_DRAFT', 'Requisition', pr.id)

        db.session.commit()
        flash(f'PR {pr.pr_number} {"submitted for approval" if action == "submit" else "saved as draft"}.', 'success')
        return redirect(url_for('department.pr_detail', pr_id=pr.id))

    return render_template('department/create_pr.html',
                           categories=categories, suppliers=suppliers)


@department_bp.route('/pr/<int:pr_id>')
@login_required
@role_required(Role.DEPARTMENT_USER)
def pr_detail(pr_id):
    pr = db.get_or_404(Requisition, pr_id)
    if pr.requester_id != current_user.id and current_user.role != Role.ADMIN:
        abort(403)
    return render_template('department/pr_detail.html', pr=pr)


@department_bp.route('/pr/<int:pr_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required(Role.DEPARTMENT_USER)
def edit_pr(pr_id):
    pr = db.get_or_404(Requisition, pr_id)
    if pr.requester_id != current_user.id:
        abort(403)
    if pr.status not in [PRStatus.DRAFT]:
        flash('Only draft PRs can be edited.', 'warning')
        return redirect(url_for('department.pr_detail', pr_id=pr_id))

    categories = Category.query.filter_by(is_active=True).all()
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()

    if request.method == 'POST':
        action = request.form.get('action', 'draft')
        pr.urgency = request.form.get('urgency', pr.urgency)
        pr.notes = request.form.get('notes', '').strip()
        required_by_str = request.form.get('required_by', '')
        if required_by_str:
            try:
                pr.required_by = datetime.strptime(required_by_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        # Delete old items and re-add
        for old in pr.items:
            db.session.delete(old)
        db.session.flush()

        item_names = request.form.getlist('item_name[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        units = request.form.getlist('unit[]')
        cat_ids = request.form.getlist('category_id[]')
        justifications = request.form.getlist('justification[]')
        supp_ids = request.form.getlist('preferred_supplier_id[]')

        for i, name in enumerate(item_names):
            if not name.strip():
                continue
            item = RequisitionItem(
                requisition_id=pr.id,
                item_name=name.strip(),
                quantity=float(quantities[i]) if i < len(quantities) else 1,
                unit_price=float(unit_prices[i]) if i < len(unit_prices) else 0,
                unit=units[i] if i < len(units) else 'Units',
                justification=justifications[i].strip() if i < len(justifications) else '',
            )
            if i < len(cat_ids) and cat_ids[i]:
                item.category_id = int(cat_ids[i])
            if i < len(supp_ids) and supp_ids[i]:
                item.preferred_supplier_id = int(supp_ids[i])
            db.session.add(item)

        pr.recalculate_total()

        if action == 'submit':
            pr.submitted_at = datetime.now(timezone.utc)
            create_approval_chain(pr)
            log_action('SUBMIT_PR', 'Requisition', pr.id)

        db.session.commit()
        flash(f'PR {pr.pr_number} updated.', 'success')
        return redirect(url_for('department.pr_detail', pr_id=pr_id))

    return render_template('department/edit_pr.html', pr=pr, categories=categories, suppliers=suppliers)


@department_bp.route('/pr/<int:pr_id>/cancel', methods=['POST'])
@login_required
@role_required(Role.DEPARTMENT_USER)
def cancel_pr(pr_id):
    pr = db.get_or_404(Requisition, pr_id)
    if pr.requester_id != current_user.id:
        abort(403)
    if pr.status in [PRStatus.ORDERED, PRStatus.APPROVED]:
        flash('Cannot cancel an ordered/approved PR.', 'danger')
        return redirect(url_for('department.pr_detail', pr_id=pr_id))
    pr.status = PRStatus.CANCELLED
    log_action('CANCEL_PR', 'Requisition', pr_id)
    db.session.commit()
    flash(f'PR {pr.pr_number} cancelled.', 'warning')
    return redirect(url_for('department.dashboard'))


@department_bp.route('/my-requisitions')
@login_required
@role_required(Role.DEPARTMENT_USER)
def my_requisitions():
    status_filter = request.args.get('status', '')
    q = Requisition.query.filter_by(requester_id=current_user.id)
    if status_filter:
        q = q.filter_by(status=status_filter)
    prs = q.order_by(Requisition.created_at.desc()).all()
    return render_template('department/my_requisitions.html', prs=prs, status_filter=status_filter)
