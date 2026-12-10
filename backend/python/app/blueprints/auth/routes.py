"""
Authentication routes — login, register, logout, forgot password.
"""
from datetime import datetime, timezone, timedelta
from flask import (
    render_template, redirect, url_for, flash, request, session
)
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models import User, Role, Supplier, Department, SupplierStatus
from app.utils.audit import log_action
from . import auth_bp


# ── Helpers ──────────────────────────────────────────────────────────────────

def _redirect_after_login(user):
    """Redirect to the appropriate dashboard based on role."""
    next_page = request.args.get('next')
    if next_page:
        return redirect(next_page)
    role_map = {
        Role.ADMIN: 'admin.dashboard',
        Role.DEPARTMENT_USER: 'department.dashboard',
        Role.APPROVER: 'approver.dashboard',
        Role.PROCUREMENT_OFFICER: 'procurement.dashboard',
        Role.SUPPLIER: 'supplier_portal.dashboard',
    }
    return redirect(url_for(role_map.get(user.role, 'public.home')))


# ── Routes ───────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return _redirect_after_login(current_user)

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(email=email).first()

        if not user:
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html')

        # Check lockout
        if user.locked_until and datetime.now(timezone.utc) < user.locked_until.replace(tzinfo=timezone.utc):
            remaining = (user.locked_until.replace(tzinfo=timezone.utc) - datetime.now(timezone.utc)).seconds // 60
            flash(f'Account locked. Try again in {remaining} minute(s).', 'danger')
            return render_template('auth/login.html')

        if not user.check_password(password):
            user.login_attempts = (user.login_attempts or 0) + 1
            if user.login_attempts >= 5:
                user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
                flash('Too many failed attempts. Account locked for 15 minutes.', 'danger')
            else:
                flash(f'Invalid email or password. ({5 - user.login_attempts} attempts remaining)', 'danger')
            db.session.commit()
            return render_template('auth/login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Contact admin.', 'danger')
            return render_template('auth/login.html')

        # Successful login
        user.login_attempts = 0
        user.locked_until = None
        user.last_login = datetime.now(timezone.utc)
        db.session.commit()

        login_user(user, remember=remember)
        log_action('LOGIN', 'User', user.id, description=f'{user.full_name} logged in')
        db.session.commit()

        flash(f'Welcome back, {user.full_name}!', 'success')
        return _redirect_after_login(user)

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return _redirect_after_login(current_user)

    departments = Department.query.filter_by(is_active=True).all()

    if request.method == 'POST':
        role = request.form.get('role', Role.DEPARTMENT_USER)
        email = request.form.get('email', '').strip().lower()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        phone = request.form.get('phone', '').strip()

        # Validation
        errors = []
        if not email or '@' not in email:
            errors.append('Valid email is required.')
        if not full_name:
            errors.append('Full name is required.')
        if len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')
        if role not in [Role.DEPARTMENT_USER, Role.SUPPLIER]:
            errors.append('Invalid role selected.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register.html', departments=departments)

        # Create user
        user = User(
            email=email,
            full_name=full_name,
            role=role,
            phone=phone,
            is_active=True
        )
        user.set_password(password)

        if role == Role.DEPARTMENT_USER:
            dept_id = request.form.get('department_id')
            if dept_id:
                user.department_id = int(dept_id)

        db.session.add(user)
        db.session.flush()  # Get user.id

        # Create supplier profile
        if role == Role.SUPPLIER:
            supplier = Supplier(
                user_id=user.id,
                company_name=request.form.get('company_name', '').strip(),
                gst_id=request.form.get('gst_id', '').strip(),
                contact_person=full_name,
                email=email,
                phone=phone,
                address=request.form.get('address', '').strip(),
                bank_name=request.form.get('bank_name', '').strip(),
                bank_account=request.form.get('bank_account', '').strip(),
                bank_ifsc=request.form.get('bank_ifsc', '').strip(),
                status=SupplierStatus.PENDING
            )
            cat_id = request.form.get('category_id')
            if cat_id:
                supplier.category_id = int(cat_id)
            db.session.add(supplier)
            user.is_active = False  # Supplier needs admin validation

        log_action('REGISTER', 'User', user.id, description=f'New user registered: {email}')
        db.session.commit()

        if role == Role.SUPPLIER:
            flash('Registration submitted! Your account is pending admin validation.', 'info')
        else:
            flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', departments=departments)


@auth_bp.route('/logout')
@login_required
def logout():
    log_action('LOGOUT', 'User', current_user.id, description=f'{current_user.full_name} logged out')
    db.session.commit()
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('public.home'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        # Always show same message for security
        flash('If that email is registered, a reset link will be sent (demo: contact admin directly).', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/forgot_password.html')


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile / settings / API key management."""
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_profile':
            current_user.full_name = request.form.get('full_name', current_user.full_name).strip()
            current_user.phone = request.form.get('phone', '').strip()
            db.session.commit()
            flash('Profile updated.', 'success')

        elif action == 'change_password':
            old_pw = request.form.get('old_password', '')
            new_pw = request.form.get('new_password', '')
            confirm = request.form.get('confirm_password', '')
            if not current_user.check_password(old_pw):
                flash('Current password is incorrect.', 'danger')
            elif len(new_pw) < 8:
                flash('New password must be at least 8 characters.', 'danger')
            elif new_pw != confirm:
                flash('Passwords do not match.', 'danger')
            else:
                current_user.set_password(new_pw)
                log_action('CHANGE_PASSWORD', 'User', current_user.id)
                db.session.commit()
                flash('Password changed successfully.', 'success')

        elif action == 'generate_api_token':
            token = current_user.generate_api_token()
            log_action('GENERATE_API_TOKEN', 'User', current_user.id)
            db.session.commit()
            flash(f'New API token generated: {token}', 'success')

        elif action == 'revoke_api_token':
            current_user.revoke_api_token()
            log_action('REVOKE_API_TOKEN', 'User', current_user.id)
            db.session.commit()
            flash('API token revoked.', 'warning')

    return render_template('auth/profile.html', user=current_user)


@auth_bp.route('/notifications')
@login_required
def notifications():
    """Mark all notifications as read and list them."""
    notifs = current_user.notifications.order_by(
        db.text('created_at DESC')
    ).limit(100).all()
    # Mark all as read
    current_user.notifications.filter_by(is_read=False).update({'is_read': True})
    db.session.commit()
    return render_template('auth/notifications.html', notifications=notifs)
