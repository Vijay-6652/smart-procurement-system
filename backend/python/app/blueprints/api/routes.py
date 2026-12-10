"""
REST API v1 blueprint — token authentication, JSON responses.
"""
from datetime import datetime, timezone
from functools import wraps
from flask import request, jsonify
from sqlalchemy import func
from app.extensions import db
from app.models import (
    User, Supplier, Requisition, PurchaseOrder, Category, Department,
    SupplierStatus, PRStatus, POStatus, RequisitionItem
)
from . import api_bp


# ── Auth ──────────────────────────────────────────────────────────────────────

def token_required(f):
    """Decorator that checks Bearer token in Authorization header."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth = request.headers.get('Authorization', '')
        if auth.startswith('Bearer '):
            token = auth[7:]
        if not token:
            token = request.args.get('api_token')

        if not token:
            return jsonify({'error': 'API token required', 'code': 401}), 401

        user = User.query.filter_by(api_token=token, is_active=True).first()
        if not user:
            return jsonify({'error': 'Invalid or expired API token', 'code': 401}), 401

        return f(user, *args, **kwargs)
    return decorated


def paginate_query(query, schema_fn, default_per_page=20):
    """Helper to paginate a query and return JSON."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', default_per_page, type=int), 100)
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'data': [schema_fn(item) for item in paginated.items],
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': paginated.total,
            'pages': paginated.pages
        }
    })


# ── Schemas ───────────────────────────────────────────────────────────────────

def supplier_schema(s):
    return {
        'id': s.id,
        'company_name': s.company_name,
        'email': s.email,
        'phone': s.phone,
        'status': s.status,
        'category': s.category.name if s.category else None,
        'overall_score': s.overall_score,
        'created_at': s.created_at.isoformat()
    }


def requisition_schema(r):
    return {
        'id': r.id,
        'pr_number': r.pr_number,
        'department': r.department.name if r.department else None,
        'requester': r.requester.full_name,
        'status': r.status,
        'total_amount': r.total_amount,
        'urgency': r.urgency,
        'created_at': r.created_at.isoformat(),
        'items_count': len(r.items)
    }


def po_schema(p):
    return {
        'id': p.id,
        'po_number': p.po_number,
        'supplier': p.supplier.company_name,
        'status': p.status,
        'total_amount': p.total_amount,
        'net_amount': p.net_amount,
        'delivery_date': str(p.delivery_date) if p.delivery_date else None,
        'created_at': p.created_at.isoformat()
    }


def category_schema(c):
    return {
        'id': c.id,
        'name': c.name,
        'code': c.code,
        'description': c.description,
        'is_active': c.is_active
    }


def department_schema(d):
    return {
        'id': d.id,
        'name': d.name,
        'code': d.code,
        'budget': d.budget,
        'used_budget': d.used_budget,
        'remaining_budget': d.remaining_budget,
        'is_active': d.is_active
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@api_bp.route('/ping')
def ping():
    return jsonify({'status': 'ok', 'service': 'ProcureSphere API v1',
                    'timestamp': datetime.now(timezone.utc).isoformat()})


# Suppliers
@api_bp.route('/suppliers', methods=['GET'])
@token_required
def list_suppliers(current_user):
    q = Supplier.query.order_by(Supplier.company_name)
    status = request.args.get('status')
    if status:
        q = q.filter_by(status=status)
    return paginate_query(q, supplier_schema)


@api_bp.route('/suppliers/<int:supplier_id>', methods=['GET'])
@token_required
def get_supplier(current_user, supplier_id):
    s = db.get_or_404(Supplier, supplier_id)
    return jsonify(supplier_schema(s))


@api_bp.route('/suppliers', methods=['POST'])
@token_required
def create_supplier(current_user):
    if current_user.role not in ['Admin', 'Procurement Officer']:
        return jsonify({'error': 'Insufficient permissions', 'code': 403}), 403
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required', 'code': 400}), 400
    s = Supplier(
        company_name=data.get('company_name', ''),
        email=data.get('email', ''),
        contact_person=data.get('contact_person', ''),
        phone=data.get('phone', ''),
        address=data.get('address', ''),
        gst_id=data.get('gst_id', ''),
        status=SupplierStatus.ACTIVE
    )
    db.session.add(s)
    db.session.commit()
    return jsonify(supplier_schema(s)), 201


# Requisitions
@api_bp.route('/requisitions', methods=['GET'])
@token_required
def list_requisitions(current_user):
    q = Requisition.query.order_by(Requisition.created_at.desc())
    status = request.args.get('status')
    if status:
        q = q.filter_by(status=status)
    if current_user.role == 'Department User':
        q = q.filter_by(requester_id=current_user.id)
    return paginate_query(q, requisition_schema)


@api_bp.route('/requisitions/<int:pr_id>', methods=['GET'])
@token_required
def get_requisition(current_user, pr_id):
    r = db.get_or_404(Requisition, pr_id)
    data = requisition_schema(r)
    data['items'] = [{'item_name': i.item_name, 'quantity': i.quantity,
                      'unit_price': i.unit_price, 'total': i.total_price} for i in r.items]
    return jsonify(data)


# Purchase Orders
@api_bp.route('/purchase-orders', methods=['GET'])
@token_required
def list_pos(current_user):
    q = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc())
    status = request.args.get('status')
    if status:
        q = q.filter_by(status=status)
    if current_user.role == 'Supplier':
        supplier = Supplier.query.filter_by(user_id=current_user.id).first()
        if supplier:
            q = q.filter_by(supplier_id=supplier.id)
    return paginate_query(q, po_schema)


@api_bp.route('/purchase-orders/<int:po_id>', methods=['GET'])
@token_required
def get_po(current_user, po_id):
    p = db.get_or_404(PurchaseOrder, po_id)
    data = po_schema(p)
    data['items'] = [{'item_name': i.item_name, 'quantity': i.quantity,
                      'unit_price': i.unit_price, 'delivered': i.delivered_quantity} for i in p.items]
    return jsonify(data)


# Categories
@api_bp.route('/categories', methods=['GET'])
@token_required
def list_categories(current_user):
    cats = Category.query.filter_by(is_active=True).order_by(Category.name).all()
    return jsonify({'data': [category_schema(c) for c in cats]})


# Departments
@api_bp.route('/departments', methods=['GET'])
@token_required
def list_departments(current_user):
    depts = Department.query.filter_by(is_active=True).order_by(Department.name).all()
    return jsonify({'data': [department_schema(d) for d in depts]})


# Spend Summary
@api_bp.route('/spend-summary', methods=['GET'])
@token_required
def spend_summary(current_user):
    total = db.session.query(func.sum(PurchaseOrder.total_amount))\
                      .filter(PurchaseOrder.status.notin_([POStatus.CANCELLED])).scalar() or 0
    by_dept = db.session.query(
        Department.name, func.sum(PurchaseOrder.total_amount)
    ).join(Requisition, Requisition.department_id == Department.id)\
     .join(PurchaseOrder, PurchaseOrder.requisition_id == Requisition.id)\
     .filter(PurchaseOrder.status.notin_([POStatus.CANCELLED]))\
     .group_by(Department.name).all()

    return jsonify({
        'total_spend': round(total, 2),
        'by_department': [{'department': name, 'amount': round(amt or 0, 2)} for name, amt in by_dept],
        'po_count': PurchaseOrder.query.filter(PurchaseOrder.status.notin_([POStatus.CANCELLED])).count(),
        'active_suppliers': Supplier.query.filter_by(status=SupplierStatus.ACTIVE).count()
    })


# API Docs page
@api_bp.route('/docs')
def api_docs():
    from flask import render_template
    return render_template('api_docs.html')
