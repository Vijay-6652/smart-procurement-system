"""
Reports blueprint — spend analysis, supplier performance, PDF/Excel downloads.
"""
from datetime import datetime, date
from flask import render_template, request, make_response
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    PurchaseOrder, Requisition, Supplier, Department, Category,
    POStatus, PRStatus, SupplierStatus, Role, Approval, ApprovalStatus
)
from app.utils.decorators import role_required
from app.utils.pdf_gen import generate_report_pdf
from app.utils.excel_gen import generate_report_excel
from . import reports_bp


def _parse_date(val, default=None):
    if not val:
        return default
    try:
        return datetime.strptime(val, '%Y-%m-%d').date()
    except ValueError:
        return default


def _spend_data(dept_id=None, cat_id=None, date_from=None, date_to=None):
    """Return filtered PO query."""
    q = PurchaseOrder.query.filter(
        PurchaseOrder.status.notin_([POStatus.CANCELLED])
    )
    if dept_id:
        q = q.join(Requisition, PurchaseOrder.requisition_id == Requisition.id)\
              .filter(Requisition.department_id == int(dept_id))
    if date_from:
        q = q.filter(PurchaseOrder.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        q = q.filter(PurchaseOrder.created_at <= datetime.combine(date_to, datetime.max.time()))
    return q


@reports_bp.route('/')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def index():
    return render_template('reports/index.html')


@reports_bp.route('/spend-analysis')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def spend_analysis():
    dept_id = request.args.get('dept_id', '')
    cat_id = request.args.get('cat_id', '')
    date_from = _parse_date(request.args.get('date_from'))
    date_to = _parse_date(request.args.get('date_to'))

    pos = _spend_data(dept_id, cat_id, date_from, date_to).all()
    total_spend = sum(p.total_amount for p in pos)

    # Spend by department
    dept_spend = db.session.query(
        Department.name,
        func.sum(PurchaseOrder.total_amount)
    ).join(Requisition, Requisition.department_id == Department.id)\
     .join(PurchaseOrder, PurchaseOrder.requisition_id == Requisition.id)\
     .filter(PurchaseOrder.status.notin_([POStatus.CANCELLED]))\
     .group_by(Department.name).all()

    # Spend by category
    cat_spend = db.session.query(
        Category.name,
        func.count(PurchaseOrder.id),
        func.sum(PurchaseOrder.total_amount)
    ).join(Requisition, Requisition.id == PurchaseOrder.requisition_id)\
     .join(db.session.query(Category).subquery(), False)\
     .group_by(Category.name).all() if False else []

    # Monthly trend (last 6 months)
    monthly_spend = db.session.query(
        func.strftime('%Y-%m', PurchaseOrder.created_at).label('month'),
        func.sum(PurchaseOrder.total_amount).label('total')
    ).filter(PurchaseOrder.status.notin_([POStatus.CANCELLED]))\
     .group_by('month').order_by('month').limit(12).all()

    departments = Department.query.filter_by(is_active=True).all()
    categories = Category.query.filter_by(is_active=True).all()

    return render_template('reports/spend_analysis.html',
                           pos=pos, total_spend=total_spend,
                           dept_spend=dept_spend, monthly_spend=monthly_spend,
                           departments=departments, categories=categories,
                           dept_id=dept_id, date_from=date_from, date_to=date_to)


@reports_bp.route('/supplier-performance')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def supplier_performance():
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE)\
                              .order_by(Supplier.overall_score.desc()).all()
    return render_template('reports/supplier_performance.html', suppliers=suppliers)


@reports_bp.route('/pending-approvals')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def pending_approvals():
    pending = Requisition.query.filter_by(status=PRStatus.PENDING)\
                               .order_by(Requisition.submitted_at).all()
    return render_template('reports/pending_approvals.html', prs=pending)


@reports_bp.route('/po-status')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def po_status():
    status_filter = request.args.get('status', '')
    q = PurchaseOrder.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    pos = q.order_by(PurchaseOrder.created_at.desc()).all()
    status_counts = {s: PurchaseOrder.query.filter_by(status=s).count()
                     for s in [POStatus.CREATED, POStatus.SENT, POStatus.ACKNOWLEDGED,
                                POStatus.PARTIAL, POStatus.DELIVERED, POStatus.INVOICED,
                                POStatus.CLOSED, POStatus.CANCELLED]}
    return render_template('reports/po_status.html', pos=pos, status_counts=status_counts,
                           status_filter=status_filter)


@reports_bp.route('/budget-utilization')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def budget_utilization():
    departments = Department.query.filter_by(is_active=True).all()
    return render_template('reports/budget_utilization.html', departments=departments)


# ── PDF Downloads ─────────────────────────────────────────────────────────────

@reports_bp.route('/spend-analysis/pdf')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def spend_analysis_pdf():
    pos = PurchaseOrder.query.filter(PurchaseOrder.status.notin_([POStatus.CANCELLED])).all()
    headers = ['PO Number', 'Supplier', 'Status', 'Date', 'Amount (₹)']
    rows = [[p.po_number, p.supplier.company_name, p.status,
             p.created_at.strftime('%d %b %Y'), f'{p.total_amount:,.2f}'] for p in pos]
    pdf = generate_report_pdf('Spend Analysis Report', headers, rows)
    resp = make_response(pdf)
    resp.headers['Content-Type'] = 'application/pdf'
    resp.headers['Content-Disposition'] = 'attachment; filename=spend_analysis.pdf'
    return resp


@reports_bp.route('/spend-analysis/excel')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def spend_analysis_excel():
    pos = PurchaseOrder.query.filter(PurchaseOrder.status.notin_([POStatus.CANCELLED])).all()
    headers = ['PO Number', 'Supplier', 'Status', 'Date', 'Amount (₹)']
    rows = [[p.po_number, p.supplier.company_name, p.status,
             p.created_at.strftime('%d %b %Y'), p.total_amount] for p in pos]
    xl = generate_report_excel('Spend Analysis', headers, rows)
    resp = make_response(xl)
    resp.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    resp.headers['Content-Disposition'] = 'attachment; filename=spend_analysis.xlsx'
    return resp


@reports_bp.route('/supplier-performance/pdf')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def supplier_performance_pdf():
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()
    headers = ['Supplier', 'Category', 'Delivery', 'Quality', 'Price', 'Overall']
    rows = [[s.company_name,
             s.category.name if s.category else 'N/A',
             str(s.avg_delivery_score),
             str(s.avg_quality_score),
             str(s.avg_price_score),
             str(s.overall_score)] for s in suppliers]
    pdf = generate_report_pdf('Supplier Performance Report', headers, rows)
    resp = make_response(pdf)
    resp.headers['Content-Type'] = 'application/pdf'
    resp.headers['Content-Disposition'] = 'attachment; filename=supplier_performance.pdf'
    return resp


@reports_bp.route('/supplier-performance/excel')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def supplier_performance_excel():
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()
    headers = ['Supplier', 'Category', 'Delivery Score', 'Quality Score', 'Price Score', 'Overall Score']
    rows = [[s.company_name,
             s.category.name if s.category else 'N/A',
             s.avg_delivery_score, s.avg_quality_score,
             s.avg_price_score, s.overall_score] for s in suppliers]
    xl = generate_report_excel('Supplier Performance', headers, rows)
    resp = make_response(xl)
    resp.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    resp.headers['Content-Disposition'] = 'attachment; filename=supplier_performance.xlsx'
    return resp


@reports_bp.route('/pending-approvals/pdf')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def pending_approvals_pdf():
    prs = Requisition.query.filter_by(status=PRStatus.PENDING).all()
    headers = ['PR Number', 'Department', 'Requester', 'Amount (₹)', 'Submitted']
    rows = [[pr.pr_number, pr.department.name if pr.department else 'N/A',
             pr.requester.full_name,
             f'{pr.total_amount:,.2f}',
             pr.submitted_at.strftime('%d %b %Y') if pr.submitted_at else 'N/A'] for pr in prs]
    pdf = generate_report_pdf('Pending Approvals Report', headers, rows)
    resp = make_response(pdf)
    resp.headers['Content-Type'] = 'application/pdf'
    resp.headers['Content-Disposition'] = 'attachment; filename=pending_approvals.pdf'
    return resp


@reports_bp.route('/pending-approvals/excel')
@login_required
@role_required(Role.ADMIN, Role.PROCUREMENT_OFFICER)
def pending_approvals_excel():
    prs = Requisition.query.filter_by(status=PRStatus.PENDING).all()
    headers = ['PR Number', 'Department', 'Requester', 'Amount (₹)', 'Submitted', 'Urgency']
    rows = [[pr.pr_number, pr.department.name if pr.department else 'N/A',
             pr.requester.full_name, pr.total_amount,
             pr.submitted_at.strftime('%d %b %Y') if pr.submitted_at else 'N/A',
             pr.urgency] for pr in prs]
    xl = generate_report_excel('Pending Approvals', headers, rows)
    resp = make_response(xl)
    resp.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    resp.headers['Content-Disposition'] = 'attachment; filename=pending_approvals.xlsx'
    return resp
