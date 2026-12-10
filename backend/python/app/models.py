"""
ProcureSphere — Database Models
All SQLAlchemy ORM models for the procurement system.
"""
from datetime import datetime, timezone
import secrets
from app.extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


# ─────────────────────────────────────────────
# ENUMS / CONSTANTS
# ─────────────────────────────────────────────
class Role:
    ADMIN = 'Admin'
    DEPARTMENT_USER = 'Department User'
    APPROVER = 'Approver'
    PROCUREMENT_OFFICER = 'Procurement Officer'
    SUPPLIER = 'Supplier'
    ALL = [ADMIN, DEPARTMENT_USER, APPROVER, PROCUREMENT_OFFICER, SUPPLIER]


class PRStatus:
    DRAFT = 'Draft'
    PENDING = 'Pending'
    APPROVED = 'Approved'
    REJECTED = 'Rejected'
    CANCELLED = 'Cancelled'
    ORDERED = 'Ordered'


class POStatus:
    CREATED = 'Created'
    SENT = 'Sent to Supplier'
    ACKNOWLEDGED = 'Acknowledged'
    PARTIAL = 'Partially Delivered'
    DELIVERED = 'Delivered'
    INVOICED = 'Invoiced'
    CLOSED = 'Closed'
    CANCELLED = 'Cancelled'


class SupplierStatus:
    PENDING = 'Pending Validation'
    ACTIVE = 'Active'
    BLACKLISTED = 'Blacklisted'
    REJECTED = 'Rejected'


class ApprovalStatus:
    PENDING = 'Pending'
    APPROVED = 'Approved'
    REJECTED = 'Rejected'
    SENT_BACK = 'Sent Back'


# ─────────────────────────────────────────────
# USER
# ─────────────────────────────────────────────
class User(UserMixin, db.Model):
    """System user with role-based access."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=Role.DEPARTMENT_USER)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    api_token = db.Column(db.String(64), unique=True, nullable=True, index=True)
    login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    avatar_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime, nullable=True)

    # Supplier profile (only if role == Supplier)
    supplier = db.relationship('Supplier', back_populates='user', uselist=False, lazy='select',
                              foreign_keys='Supplier.user_id')
    department = db.relationship('Department', back_populates='members', foreign_keys=[department_id])
    notifications = db.relationship('Notification', back_populates='user', lazy='dynamic')
    approvals = db.relationship('Approval', back_populates='approver', lazy='dynamic')
    audit_logs = db.relationship('AuditLog', back_populates='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_api_token(self):
        self.api_token = secrets.token_hex(32)
        return self.api_token

    def revoke_api_token(self):
        self.api_token = None

    @property
    def unread_notifications_count(self):
        return self.notifications.filter_by(is_read=False).count()

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'


# ─────────────────────────────────────────────
# DEPARTMENT
# ─────────────────────────────────────────────
class Department(db.Model):
    """Organizational department with budget tracking."""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
    budget = db.Column(db.Float, default=0.0)
    used_budget = db.Column(db.Float, default=0.0)
    head_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    head = db.relationship('User', foreign_keys=[head_user_id])
    members = db.relationship('User', back_populates='department', foreign_keys='User.department_id')
    requisitions = db.relationship('Requisition', back_populates='department', lazy='dynamic')
    approval_rules = db.relationship('ApprovalRule', back_populates='department', lazy='dynamic')

    @property
    def remaining_budget(self):
        return self.budget - self.used_budget

    @property
    def budget_utilization_pct(self):
        if self.budget == 0:
            return 0
        return round((self.used_budget / self.budget) * 100, 1)

    def __repr__(self):
        return f'<Department {self.name}>'


# ─────────────────────────────────────────────
# CATEGORY
# ─────────────────────────────────────────────
class Category(db.Model):
    """Procurement category (hierarchical)."""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    children = db.relationship('Category', backref=db.backref('parent', remote_side=[id]))
    items = db.relationship('RequisitionItem', back_populates='category', lazy='dynamic')
    suppliers = db.relationship('Supplier', back_populates='category', lazy='dynamic')

    def __repr__(self):
        return f'<Category {self.name}>'


# ─────────────────────────────────────────────
# SUPPLIER
# ─────────────────────────────────────────────
class Supplier(db.Model):
    """Supplier/vendor profile."""
    __tablename__ = 'suppliers'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    company_name = db.Column(db.String(150), nullable=False)
    gst_id = db.Column(db.String(50), nullable=True)
    contact_person = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    bank_name = db.Column(db.String(100), nullable=True)
    bank_account = db.Column(db.String(50), nullable=True)
    bank_ifsc = db.Column(db.String(20), nullable=True)
    status = db.Column(db.String(30), default=SupplierStatus.PENDING, nullable=False)
    overall_score = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    validated_at = db.Column(db.DateTime, nullable=True)
    validated_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    user = db.relationship('User', back_populates='supplier', foreign_keys=[user_id])
    category = db.relationship('Category', back_populates='suppliers', foreign_keys=[category_id])
    ratings = db.relationship('SupplierRating', back_populates='supplier', lazy='dynamic')
    purchase_orders = db.relationship('PurchaseOrder', back_populates='supplier', lazy='dynamic')
    validated_by = db.relationship('User', foreign_keys=[validated_by_id])

    @property
    def avg_delivery_score(self):
        ratings = self.ratings.all()
        if not ratings:
            return 0
        return round(sum(r.delivery_score for r in ratings) / len(ratings), 1)

    @property
    def avg_quality_score(self):
        ratings = self.ratings.all()
        if not ratings:
            return 0
        return round(sum(r.quality_score for r in ratings) / len(ratings), 1)

    @property
    def avg_price_score(self):
        ratings = self.ratings.all()
        if not ratings:
            return 0
        return round(sum(r.price_score for r in ratings) / len(ratings), 1)

    def recalculate_score(self):
        ratings = self.ratings.all()
        if ratings:
            total = sum((r.delivery_score + r.quality_score + r.price_score) / 3 for r in ratings)
            self.overall_score = round(total / len(ratings), 2)

    def __repr__(self):
        return f'<Supplier {self.company_name}>'


class SupplierRating(db.Model):
    """Rating given to a supplier after PO completion."""
    __tablename__ = 'supplier_ratings'

    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=True)
    rated_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    delivery_score = db.Column(db.Float, default=5.0)
    quality_score = db.Column(db.Float, default=5.0)
    price_score = db.Column(db.Float, default=5.0)
    comments = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    supplier = db.relationship('Supplier', back_populates='ratings')
    purchase_order = db.relationship('PurchaseOrder', back_populates='ratings')


# ─────────────────────────────────────────────
# APPROVAL RULES
# ─────────────────────────────────────────────
class ApprovalRule(db.Model):
    """Configurable approval threshold rules per department."""
    __tablename__ = 'approval_rules'

    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)  # None = global
    min_amount = db.Column(db.Float, default=0.0)
    max_amount = db.Column(db.Float, nullable=True)  # None = unlimited
    level = db.Column(db.Integer, nullable=False)  # 1, 2, 3
    approver_role = db.Column(db.String(50), nullable=False)
    approver_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    description = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    department = db.relationship('Department', back_populates='approval_rules')
    approver_user = db.relationship('User', foreign_keys=[approver_user_id])

    def __repr__(self):
        return f'<ApprovalRule L{self.level} {self.min_amount}-{self.max_amount}>'


# ─────────────────────────────────────────────
# REQUISITION
# ─────────────────────────────────────────────
class Requisition(db.Model):
    """Purchase Requisition (PR)."""
    __tablename__ = 'requisitions'

    id = db.Column(db.Integer, primary_key=True)
    pr_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    requester_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(30), default=PRStatus.DRAFT, nullable=False)
    total_amount = db.Column(db.Float, default=0.0)
    urgency = db.Column(db.String(20), default='Normal')  # Low, Normal, High, Critical
    notes = db.Column(db.Text, nullable=True)
    required_by = db.Column(db.Date, nullable=True)
    current_approval_level = db.Column(db.Integer, default=0)
    rejection_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    submitted_at = db.Column(db.DateTime, nullable=True)

    department = db.relationship('Department', back_populates='requisitions')
    requester = db.relationship('User', foreign_keys=[requester_id])
    items = db.relationship('RequisitionItem', back_populates='requisition', cascade='all, delete-orphan')
    approvals = db.relationship('Approval', back_populates='requisition', cascade='all, delete-orphan', order_by='Approval.level')
    purchase_orders = db.relationship('PurchaseOrder', back_populates='requisition', lazy='dynamic')

    def recalculate_total(self):
        self.total_amount = sum(item.total_price for item in self.items)

    def __repr__(self):
        return f'<Requisition {self.pr_number}>'


class RequisitionItem(db.Model):
    """Line item in a Purchase Requisition."""
    __tablename__ = 'requisition_items'

    id = db.Column(db.Integer, primary_key=True)
    requisition_id = db.Column(db.Integer, db.ForeignKey('requisitions.id'), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    quantity = db.Column(db.Float, nullable=False, default=1)
    unit = db.Column(db.String(30), default='Units')
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    justification = db.Column(db.Text, nullable=True)
    preferred_supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=True)

    requisition = db.relationship('Requisition', back_populates='items')
    category = db.relationship('Category', back_populates='items', foreign_keys=[category_id])
    preferred_supplier = db.relationship('Supplier', foreign_keys=[preferred_supplier_id])

    @property
    def total_price(self):
        return self.quantity * self.unit_price


# ─────────────────────────────────────────────
# APPROVAL
# ─────────────────────────────────────────────
class Approval(db.Model):
    """Approval record for a requisition at a given level."""
    __tablename__ = 'approvals'

    id = db.Column(db.Integer, primary_key=True)
    requisition_id = db.Column(db.Integer, db.ForeignKey('requisitions.id'), nullable=False)
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    level = db.Column(db.Integer, nullable=False)
    approver_role = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default=ApprovalStatus.PENDING)
    comments = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    acted_at = db.Column(db.DateTime, nullable=True)
    due_date = db.Column(db.DateTime, nullable=True)

    requisition = db.relationship('Requisition', back_populates='approvals')
    approver = db.relationship('User', back_populates='approvals')

    def __repr__(self):
        return f'<Approval {self.requisition_id} L{self.level} {self.status}>'


# ─────────────────────────────────────────────
# PURCHASE ORDER
# ─────────────────────────────────────────────
class PurchaseOrder(db.Model):
    """Purchase Order generated from an approved requisition."""
    __tablename__ = 'purchase_orders'

    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    requisition_id = db.Column(db.Integer, db.ForeignKey('requisitions.id'), nullable=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    officer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(30), default=POStatus.CREATED, nullable=False)
    delivery_date = db.Column(db.Date, nullable=True)
    delivery_address = db.Column(db.Text, nullable=True)
    terms = db.Column(db.Text, nullable=True)
    total_amount = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    acknowledged_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)

    requisition = db.relationship('Requisition', back_populates='purchase_orders')
    supplier = db.relationship('Supplier', back_populates='purchase_orders')
    officer = db.relationship('User', foreign_keys=[officer_id])
    items = db.relationship('POItem', back_populates='purchase_order', cascade='all, delete-orphan')
    goods_receipts = db.relationship('GoodsReceipt', back_populates='purchase_order', lazy='dynamic')
    invoices = db.relationship('Invoice', back_populates='purchase_order', lazy='dynamic')
    ratings = db.relationship('SupplierRating', back_populates='purchase_order', lazy='dynamic')

    def recalculate_total(self):
        self.total_amount = sum(item.total_price for item in self.items)

    @property
    def net_amount(self):
        return self.total_amount + self.tax_amount - self.discount_amount

    def __repr__(self):
        return f'<PurchaseOrder {self.po_number}>'


class POItem(db.Model):
    """Line item in a Purchase Order."""
    __tablename__ = 'po_items'

    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    item_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    quantity = db.Column(db.Float, nullable=False, default=1)
    unit = db.Column(db.String(30), default='Units')
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    delivered_quantity = db.Column(db.Float, default=0.0)

    purchase_order = db.relationship('PurchaseOrder', back_populates='items')

    @property
    def total_price(self):
        return self.quantity * self.unit_price

    @property
    def fulfillment_pct(self):
        if self.quantity == 0:
            return 0
        return round((self.delivered_quantity / self.quantity) * 100, 1)


# ─────────────────────────────────────────────
# GOODS RECEIPT
# ─────────────────────────────────────────────
class GoodsReceipt(db.Model):
    """Record of goods received against a PO."""
    __tablename__ = 'goods_receipts'

    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    received_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    receipt_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    notes = db.Column(db.Text, nullable=True)
    condition = db.Column(db.String(50), default='Good')  # Good, Damaged, Partial

    purchase_order = db.relationship('PurchaseOrder', back_populates='goods_receipts')
    received_by = db.relationship('User')


# ─────────────────────────────────────────────
# INVOICE
# ─────────────────────────────────────────────
class Invoice(db.Model):
    """Supplier invoice linked to a PO."""
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    invoice_number = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    invoice_date = db.Column(db.Date, nullable=True)
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(30), default='Submitted')  # Submitted, Verified, Paid, Disputed
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    purchase_order = db.relationship('PurchaseOrder', back_populates='invoices')
    supplier = db.relationship('Supplier')


# ─────────────────────────────────────────────
# NOTIFICATION
# ─────────────────────────────────────────────
class Notification(db.Model):
    """In-app notification for a user."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    icon = db.Column(db.String(50), default='bi-bell')
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', back_populates='notifications')

    def __repr__(self):
        return f'<Notification {self.user_id}: {self.message[:30]}>'


# ─────────────────────────────────────────────
# AUDIT LOG
# ─────────────────────────────────────────────
class AuditLog(db.Model):
    """Immutable audit trail of all significant actions."""
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    entity = db.Column(db.String(50), nullable=True)
    entity_id = db.Column(db.Integer, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    before_value = db.Column(db.Text, nullable=True)
    after_value = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = db.relationship('User', back_populates='audit_logs')

    def __repr__(self):
        return f'<AuditLog {self.action} by {self.user_id}>'


# ─────────────────────────────────────────────
# CONTACT MESSAGE
# ─────────────────────────────────────────────
class ContactMessage(db.Model):
    """Message submitted through the public Contact form."""
    __tablename__ = 'contact_messages'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(100), nullable=True)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<ContactMessage from {self.email}>'


# ─────────────────────────────────────────────
# API TOKEN
# ─────────────────────────────────────────────
class APIToken(db.Model):
    """Named API tokens per user (stored on User.api_token for simplicity)."""
    __tablename__ = 'api_tokens'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), default='Default Token')
    is_active = db.Column(db.Boolean, default=True)
    last_used = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User')
