"""
Supplier Portal blueprint routes.
"""
from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models import (
    PurchaseOrder, POItem, GoodsReceipt, Invoice,
    Supplier, SupplierStatus, POStatus, Role
)
from app.utils.decorators import role_required
from app.utils.audit import log_action
from . import supplier_portal_bp


def _get_supplier():
    """Get the supplier profile for the current user."""
    supplier = Supplier.query.filter_by(user_id=current_user.id).first()
    return supplier


@supplier_portal_bp.route('/dashboard')
@login_required
@role_required(Role.SUPPLIER)
def dashboard():
    supplier = _get_supplier()
    if not supplier:
        flash('Supplier profile not found. Contact admin.', 'danger')
        return redirect(url_for('auth.profile'))

    pos = PurchaseOrder.query.filter_by(supplier_id=supplier.id).order_by(PurchaseOrder.created_at.desc()).all()
    stats = {
        'new_pos': sum(1 for p in pos if p.status == POStatus.SENT),
        'in_progress': sum(1 for p in pos if p.status in [POStatus.ACKNOWLEDGED, POStatus.PARTIAL]),
        'completed': sum(1 for p in pos if p.status == POStatus.CLOSED),
        'total_value': sum(p.total_amount for p in pos if p.status not in [POStatus.CANCELLED]),
        'performance_score': round(supplier.overall_score, 1)
    }
    recent_pos = pos[:5]
    return render_template('supplier/dashboard.html',
                           supplier=supplier, stats=stats, recent_pos=recent_pos)


@supplier_portal_bp.route('/po')
@login_required
@role_required(Role.SUPPLIER)
def my_pos():
    supplier = _get_supplier()
    if not supplier:
        abort(404)
    status_filter = request.args.get('status', '')
    q = PurchaseOrder.query.filter_by(supplier_id=supplier.id)
    if status_filter:
        q = q.filter_by(status=status_filter)
    pos = q.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template('supplier/my_pos.html', pos=pos, status_filter=status_filter)


@supplier_portal_bp.route('/po/<int:po_id>')
@login_required
@role_required(Role.SUPPLIER)
def po_detail(po_id):
    supplier = _get_supplier()
    po = db.get_or_404(PurchaseOrder, po_id)
    if po.supplier_id != supplier.id:
        abort(403)
    return render_template('supplier/po_detail.html', po=po)


@supplier_portal_bp.route('/po/<int:po_id>/acknowledge', methods=['POST'])
@login_required
@role_required(Role.SUPPLIER)
def acknowledge_po(po_id):
    supplier = _get_supplier()
    po = db.get_or_404(PurchaseOrder, po_id)
    if po.supplier_id != supplier.id:
        abort(403)
    action = request.form.get('action')  # 'acknowledge' or 'reject'
    notes = request.form.get('notes', '').strip()

    if action == 'acknowledge':
        po.status = POStatus.ACKNOWLEDGED
        po.acknowledged_at = datetime.now(timezone.utc)
        flash(f'PO {po.po_number} acknowledged.', 'success')
        log_action('ACKNOWLEDGE_PO', 'PurchaseOrder', po_id)
    elif action == 'reject':
        po.status = POStatus.CANCELLED
        po.notes = (po.notes or '') + f'\nSupplier rejection reason: {notes}'
        flash(f'PO {po.po_number} rejected.', 'warning')
        log_action('REJECT_PO', 'PurchaseOrder', po_id, description=notes)

    db.session.commit()
    return redirect(url_for('supplier_portal.po_detail', po_id=po_id))


@supplier_portal_bp.route('/po/<int:po_id>/update-delivery', methods=['POST'])
@login_required
@role_required(Role.SUPPLIER)
def update_delivery(po_id):
    supplier = _get_supplier()
    po = db.get_or_404(PurchaseOrder, po_id)
    if po.supplier_id != supplier.id:
        abort(403)

    notes = request.form.get('notes', '').strip()
    condition = request.form.get('condition', 'Good')

    receipt = GoodsReceipt(
        po_id=po_id,
        notes=f'[Supplier update] {notes}',
        condition=condition
    )
    db.session.add(receipt)

    # Update item quantities
    for item in po.items:
        key = f'shipped_qty_{item.id}'
        if key in request.form:
            item.delivered_quantity = min(float(request.form[key]), item.quantity)

    total_qty = sum(i.quantity for i in po.items)
    delivered_qty = sum(i.delivered_quantity for i in po.items)
    if delivered_qty >= total_qty:
        po.status = POStatus.DELIVERED
        po.delivered_at = datetime.now(timezone.utc)
    elif delivered_qty > 0:
        po.status = POStatus.PARTIAL

    log_action('SUPPLIER_UPDATE_DELIVERY', 'PurchaseOrder', po_id)
    db.session.commit()
    flash('Delivery status updated.', 'success')
    return redirect(url_for('supplier_portal.po_detail', po_id=po_id))


@supplier_portal_bp.route('/po/<int:po_id>/submit-invoice', methods=['POST'])
@login_required
@role_required(Role.SUPPLIER)
def submit_invoice(po_id):
    supplier = _get_supplier()
    po = db.get_or_404(PurchaseOrder, po_id)
    if po.supplier_id != supplier.id:
        abort(403)

    from datetime import date
    invoice = Invoice(
        po_id=po_id,
        supplier_id=supplier.id,
        invoice_number=request.form.get('invoice_number', '').strip(),
        amount=float(request.form.get('amount', 0)),
        invoice_date=date.today(),
        status='Submitted',
        notes=request.form.get('notes', '').strip()
    )
    due_str = request.form.get('due_date', '')
    if due_str:
        try:
            invoice.due_date = datetime.strptime(due_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    db.session.add(invoice)
    if po.status == POStatus.DELIVERED:
        po.status = POStatus.INVOICED
    log_action('SUBMIT_INVOICE', 'Invoice', None, description=f'Invoice for PO {po.po_number}')
    db.session.commit()
    flash('Invoice submitted successfully.', 'success')
    return redirect(url_for('supplier_portal.po_detail', po_id=po_id))


@supplier_portal_bp.route('/profile')
@login_required
@role_required(Role.SUPPLIER)
def supplier_profile():
    supplier = _get_supplier()
    ratings = supplier.ratings.order_by(db.text('created_at DESC')).all() if supplier else []
    return render_template('supplier/profile.html', supplier=supplier, ratings=ratings)
