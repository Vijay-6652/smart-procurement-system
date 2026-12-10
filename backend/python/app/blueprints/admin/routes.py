"""
Admin blueprint routes — full system management.
"""
from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    User, Department, Category, Supplier, ApprovalRule,
    Requisition, PurchaseOrder, AuditLog, ContactMessage,
    Notification, Role, SupplierStatus, PRStatus, POStatus
)
from app.utils.decorators import role_required
from app.utils.audit import log_action
from . import admin_bp


@admin_bp.route('/dashboard')
@login_required
@role_required(Role.ADMIN)
def dashboard():
    # Stats
    stats = {
        'total_users': User.query.count(),
        'active_suppliers': Supplier.query.filter_by(status=SupplierStatus.ACTIVE).count(),
        'pending_suppliers': Supplier.query.filter_by(status=SupplierStatus.PENDING).count(),
        'total_prs': Requisition.query.count(),
        'pending_prs': Requisition.query.filter_by(status=PRStatus.PENDING).count(),
        'total_pos': PurchaseOrder.query.count(),
        'total_spend': db.session.query(func.sum(PurchaseOrder.total_amount)).scalar() or 0,
        'total_departments': Department.query.count(),
    }
    recent_prs = Requisition.query.order_by(Requisition.created_at.desc()).limit(10).all()
    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(15).all()
    pending_suppliers = Supplier.query.filter_by(status=SupplierStatus.PENDING).limit(5).all()
    contact_messages = ContactMessage.query.filter_by(is_read=False).count()

    # Chart data — spend by department (last 6 months)
    dept_spend = db.session.query(
        Department.name,
        func.sum(PurchaseOrder.total_amount)
    ).join(Requisition, Requisition.department_id == Department.id)\
     .join(PurchaseOrder, PurchaseOrder.requisition_id == Requisition.id)\
     .group_by(Department.name).all()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_prs=recent_prs,
                           recent_logs=recent_logs,
                           pending_suppliers=pending_suppliers,
                           contact_messages=contact_messages,
                           dept_spend=dept_spend)


# ── USER MANAGEMENT ──────────────────────────────────────────────────────────

@admin_bp.route('/users')
@login_required
@role_required(Role.ADMIN)
def users():
    users = User.query.order_by(User.created_at.desc()).all()
    departments = Department.query.filter_by(is_active=True).all()
    return render_template('admin/users.html', users=users, departments=departments, roles=Role.ALL)


@admin_bp.route('/users/create', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def create_user():
    email = request.form.get('email', '').strip().lower()
    if User.query.filter_by(email=email).first():
        flash('Email already exists.', 'danger')
        return redirect(url_for('admin.users'))
    user = User(
        email=email,
        full_name=request.form.get('full_name', '').strip(),
        role=request.form.get('role', Role.DEPARTMENT_USER),
        phone=request.form.get('phone', '').strip(),
        is_active=True
    )
    dept_id = request.form.get('department_id')
    if dept_id:
        user.department_id = int(dept_id)
    user.set_password(request.form.get('password', 'Welcome@123'))
    db.session.add(user)
    log_action('CREATE_USER', 'User', None, after={'email': email, 'role': user.role})
    db.session.commit()
    flash(f'User {user.full_name} created successfully.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own account.', 'danger')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    log_action('TOGGLE_USER', 'User', user_id, description=f'Set active={user.is_active}')
    db.session.commit()
    flash(f'User {user.full_name} {"activated" if user.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/edit', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    user.full_name = request.form.get('full_name', user.full_name).strip()
    user.role = request.form.get('role', user.role)
    user.phone = request.form.get('phone', '').strip()
    dept_id = request.form.get('department_id')
    user.department_id = int(dept_id) if dept_id else None
    log_action('EDIT_USER', 'User', user_id)
    db.session.commit()
    flash('User updated.', 'success')
    return redirect(url_for('admin.users'))


# ── SUPPLIER MANAGEMENT ───────────────────────────────────────────────────────

@admin_bp.route('/suppliers')
@login_required
@role_required(Role.ADMIN)
def suppliers():
    status_filter = request.args.get('status', '')
    q = Supplier.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    suppliers = q.order_by(Supplier.created_at.desc()).all()
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('admin/suppliers.html', suppliers=suppliers,
                           categories=categories, status_filter=status_filter)


@admin_bp.route('/suppliers/<int:supplier_id>')
@login_required
@role_required(Role.ADMIN)
def supplier_detail(supplier_id):
    supplier = db.get_or_404(Supplier, supplier_id)
    return render_template('admin/supplier_detail.html', supplier=supplier)


@admin_bp.route('/suppliers/<int:supplier_id>/validate', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def validate_supplier(supplier_id):
    supplier = db.get_or_404(Supplier, supplier_id)
    action = request.form.get('action')  # 'approve' or 'reject'
    notes = request.form.get('notes', '').strip()

    if action == 'approve':
        supplier.status = SupplierStatus.ACTIVE
        supplier.validated_at = datetime.now(timezone.utc)
        supplier.validated_by_id = current_user.id
        if supplier.user:
            supplier.user.is_active = True
            n = Notification(user_id=supplier.user_id,
                             message=f'Your supplier registration has been approved! You can now log in.',
                             icon='bi-check-circle-fill', link='/supplier/dashboard')
            db.session.add(n)
        flash(f'{supplier.company_name} approved.', 'success')
        log_action('APPROVE_SUPPLIER', 'Supplier', supplier_id)
    elif action == 'reject':
        supplier.status = SupplierStatus.REJECTED
        supplier.notes = notes
        if supplier.user:
            n = Notification(user_id=supplier.user_id,
                             message=f'Your supplier registration was rejected. Reason: {notes}',
                             icon='bi-x-circle-fill', link='/')
            db.session.add(n)
        flash(f'{supplier.company_name} rejected.', 'warning')
        log_action('REJECT_SUPPLIER', 'Supplier', supplier_id)
    elif action == 'blacklist':
        supplier.status = SupplierStatus.BLACKLISTED
        flash(f'{supplier.company_name} blacklisted.', 'danger')
        log_action('BLACKLIST_SUPPLIER', 'Supplier', supplier_id)
    elif action == 'activate':
        supplier.status = SupplierStatus.ACTIVE
        if supplier.user:
            supplier.user.is_active = True
        flash(f'{supplier.company_name} re-activated.', 'success')
        log_action('ACTIVATE_SUPPLIER', 'Supplier', supplier_id)

    db.session.commit()
    return redirect(url_for('admin.supplier_detail', supplier_id=supplier_id))


@admin_bp.route('/suppliers/add', methods=['GET', 'POST'])
@login_required
@role_required(Role.ADMIN)
def add_supplier():
    categories = Category.query.filter_by(is_active=True).all()
    if request.method == 'POST':
        supplier = Supplier(
            company_name=request.form.get('company_name', '').strip(),
            gst_id=request.form.get('gst_id', '').strip(),
            contact_person=request.form.get('contact_person', '').strip(),
            email=request.form.get('email', '').strip().lower(),
            phone=request.form.get('phone', '').strip(),
            address=request.form.get('address', '').strip(),
            bank_name=request.form.get('bank_name', '').strip(),
            bank_account=request.form.get('bank_account', '').strip(),
            bank_ifsc=request.form.get('bank_ifsc', '').strip(),
            status=SupplierStatus.ACTIVE,
            validated_at=datetime.now(timezone.utc),
            validated_by_id=current_user.id
        )
        cat_id = request.form.get('category_id')
        if cat_id:
            supplier.category_id = int(cat_id)
        db.session.add(supplier)
        log_action('ADD_SUPPLIER', 'Supplier', None, after={'company': supplier.company_name})
        db.session.commit()
        flash(f'Supplier {supplier.company_name} added.', 'success')
        return redirect(url_for('admin.suppliers'))
    return render_template('admin/add_supplier.html', categories=categories)


@admin_bp.route('/suppliers/<int:supplier_id>/edit', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def edit_supplier(supplier_id):
    supplier = db.get_or_404(Supplier, supplier_id)
    supplier.company_name = request.form.get('company_name', supplier.company_name).strip()
    supplier.contact_person = request.form.get('contact_person', supplier.contact_person).strip()
    supplier.email = request.form.get('email', supplier.email).strip()
    supplier.phone = request.form.get('phone', supplier.phone).strip()
    supplier.address = request.form.get('address', '').strip()
    supplier.gst_id = request.form.get('gst_id', '').strip()
    cat_id = request.form.get('category_id')
    if cat_id:
        supplier.category_id = int(cat_id)
    log_action('EDIT_SUPPLIER', 'Supplier', supplier_id)
    db.session.commit()
    flash('Supplier updated.', 'success')
    return redirect(url_for('admin.supplier_detail', supplier_id=supplier_id))


# ── DEPARTMENTS ───────────────────────────────────────────────────────────────

@admin_bp.route('/departments')
@login_required
@role_required(Role.ADMIN)
def departments():
    depts = Department.query.order_by(Department.name).all()
    approvers = User.query.filter_by(role=Role.APPROVER, is_active=True).all()
    return render_template('admin/departments.html', departments=depts, approvers=approvers)


@admin_bp.route('/departments/create', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def create_department():
    dept = Department(
        name=request.form.get('name', '').strip(),
        code=request.form.get('code', '').strip().upper(),
        budget=float(request.form.get('budget', 0)),
        description=request.form.get('description', '').strip()
    )
    head_id = request.form.get('head_user_id')
    if head_id:
        dept.head_user_id = int(head_id)
    db.session.add(dept)
    log_action('CREATE_DEPT', 'Department', None, after={'name': dept.name})
    db.session.commit()
    flash(f'Department "{dept.name}" created.', 'success')
    return redirect(url_for('admin.departments'))


@admin_bp.route('/departments/<int:dept_id>/edit', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def edit_department(dept_id):
    dept = db.get_or_404(Department, dept_id)
    dept.name = request.form.get('name', dept.name).strip()
    dept.code = request.form.get('code', dept.code).strip().upper()
    dept.budget = float(request.form.get('budget', dept.budget))
    dept.description = request.form.get('description', '').strip()
    head_id = request.form.get('head_user_id')
    dept.head_user_id = int(head_id) if head_id else None
    log_action('EDIT_DEPT', 'Department', dept_id)
    db.session.commit()
    flash('Department updated.', 'success')
    return redirect(url_for('admin.departments'))


@admin_bp.route('/departments/<int:dept_id>/toggle', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def toggle_department(dept_id):
    dept = db.get_or_404(Department, dept_id)
    dept.is_active = not dept.is_active
    db.session.commit()
    flash(f'Department {"activated" if dept.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.departments'))


# ── CATEGORIES ────────────────────────────────────────────────────────────────

@admin_bp.route('/categories')
@login_required
@role_required(Role.ADMIN)
def categories():
    cats = Category.query.order_by(Category.name).all()
    return render_template('admin/categories.html', categories=cats)


@admin_bp.route('/categories/create', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def create_category():
    cat = Category(
        name=request.form.get('name', '').strip(),
        code=request.form.get('code', '').strip().upper(),
        description=request.form.get('description', '').strip()
    )
    parent_id = request.form.get('parent_id')
    if parent_id:
        cat.parent_id = int(parent_id)
    db.session.add(cat)
    log_action('CREATE_CATEGORY', 'Category', None, after={'name': cat.name})
    db.session.commit()
    flash(f'Category "{cat.name}" created.', 'success')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/<int:cat_id>/edit', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def edit_category(cat_id):
    cat = db.get_or_404(Category, cat_id)
    cat.name = request.form.get('name', cat.name).strip()
    cat.code = request.form.get('code', cat.code).strip().upper()
    cat.description = request.form.get('description', '').strip()
    cat.is_active = 'is_active' in request.form
    db.session.commit()
    flash('Category updated.', 'success')
    return redirect(url_for('admin.categories'))


# ── APPROVAL RULES ────────────────────────────────────────────────────────────

@admin_bp.route('/approval-rules')
@login_required
@role_required(Role.ADMIN)
def approval_rules():
    rules = ApprovalRule.query.order_by(ApprovalRule.level).all()
    departments = Department.query.filter_by(is_active=True).all()
    approvers = User.query.filter(User.role.in_([Role.APPROVER, Role.ADMIN])).filter_by(is_active=True).all()
    return render_template('admin/approval_rules.html', rules=rules,
                           departments=departments, approvers=approvers)


@admin_bp.route('/approval-rules/create', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def create_approval_rule():
    rule = ApprovalRule(
        level=int(request.form.get('level', 1)),
        min_amount=float(request.form.get('min_amount', 0)),
        max_amount=float(request.form.get('max_amount')) if request.form.get('max_amount') else None,
        approver_role=request.form.get('approver_role', Role.APPROVER),
        description=request.form.get('description', '').strip()
    )
    dept_id = request.form.get('department_id')
    if dept_id:
        rule.department_id = int(dept_id)
    approver_id = request.form.get('approver_user_id')
    if approver_id:
        rule.approver_user_id = int(approver_id)
    db.session.add(rule)
    log_action('CREATE_APPROVAL_RULE', 'ApprovalRule', None)
    db.session.commit()
    flash('Approval rule created.', 'success')
    return redirect(url_for('admin.approval_rules'))


@admin_bp.route('/approval-rules/<int:rule_id>/delete', methods=['POST'])
@login_required
@role_required(Role.ADMIN)
def delete_approval_rule(rule_id):
    rule = db.get_or_404(ApprovalRule, rule_id)
    db.session.delete(rule)
    log_action('DELETE_APPROVAL_RULE', 'ApprovalRule', rule_id)
    db.session.commit()
    flash('Approval rule deleted.', 'warning')
    return redirect(url_for('admin.approval_rules'))


# ── AUDIT LOG ─────────────────────────────────────────────────────────────────

@admin_bp.route('/audit-log')
@login_required
@role_required(Role.ADMIN)
def audit_log():
    page = request.args.get('page', 1, type=int)
    action_filter = request.args.get('action', '')
    user_filter = request.args.get('user_id', '', type=str)

    q = AuditLog.query.order_by(AuditLog.timestamp.desc())
    if action_filter:
        q = q.filter(AuditLog.action.ilike(f'%{action_filter}%'))
    if user_filter and user_filter.isdigit():
        q = q.filter_by(user_id=int(user_filter))

    logs = q.paginate(page=page, per_page=50)
    users = User.query.order_by(User.full_name).all()
    return render_template('admin/audit_log.html', logs=logs, users=users,
                           action_filter=action_filter, user_filter=user_filter)


# ── CONTACT MESSAGES ──────────────────────────────────────────────────────────

@admin_bp.route('/messages')
@login_required
@role_required(Role.ADMIN)
def messages():
    msgs = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    # Mark all as read
    for m in msgs:
        m.is_read = True
    db.session.commit()
    return render_template('admin/messages.html', messages=msgs)


# ── WORKFLOW MONITORING ───────────────────────────────────────────────────────

@admin_bp.route('/workflow-monitor')
@login_required
@role_required(Role.ADMIN)
def workflow_monitor():
    from app.models import Approval, ApprovalStatus
    pending_prs = Requisition.query.filter_by(status=PRStatus.PENDING).order_by(Requisition.submitted_at).all()
    overdue = []
    for pr in pending_prs:
        for approval in pr.approvals:
            if (approval.status == ApprovalStatus.PENDING and
                    approval.due_date and
                    approval.due_date.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc)):
                overdue.append({'pr': pr, 'approval': approval})
    return render_template('admin/workflow_monitor.html',
                           pending_prs=pending_prs, overdue=overdue)
