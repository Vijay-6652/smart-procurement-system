"""
Procurement Officer blueprint — PO management, supplier performance.
"""
from datetime import datetime, timezone, date
from flask import (
    render_template, redirect, url_for, flash, request,
    send_file, abort, make_response
)
from io import BytesIO
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Requisition, PurchaseOrder, POItem, GoodsReceipt, Invoice,
    Supplier, SupplierRating, Notification, PRStatus, POStatus,
    SupplierStatus, Role, Department
)
from app.utils.decorators import role_required
from app.utils.audit import log_action
from app.utils.pdf_gen import generate_po_pdf
from app.utils.excel_gen import generate_po_excel
from . import procurement_bp


def _po_number():
    """Generate unique PO number, safe against gaps."""
    year = datetime.now().year
    prefix = f'PO-{year}-'
    existing = PurchaseOrder.query.filter(
        PurchaseOrder.po_number.like(f'{prefix}%')
    ).with_entities(PurchaseOrder.po_number).all()
    max_num = 0
    for (pn,) in existing:
        try:
            max_num = max(max_num, int(pn[len(prefix):]))
        except (ValueError, IndexError):
            pass
    return f'{prefix}{max_num + 1:04d}'


@procurement_bp.route('/dashboard')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def dashboard():
    approved_prs = Requisition.query.filter_by(status=PRStatus.APPROVED).order_by(Requisition.submitted_at).all()
    open_pos = PurchaseOrder.query.filter(
        PurchaseOrder.status.notin_([POStatus.CLOSED, POStatus.CANCELLED])
    ).order_by(PurchaseOrder.created_at.desc()).all()

    stats = {
        'approved_prs': len(approved_prs),
        'open_pos': len(open_pos),
        'total_spend': db.session.query(func.sum(PurchaseOrder.total_amount)).scalar() or 0,
        'deliveries_due': PurchaseOrder.query.filter(
            PurchaseOrder.status.in_([POStatus.SENT, POStatus.ACKNOWLEDGED, POStatus.PARTIAL]),
            PurchaseOrder.delivery_date <= date.today()
        ).count()
    }

    top_suppliers = db.session.query(
        Supplier.company_name,
        func.count(PurchaseOrder.id).label('po_count'),
        func.sum(PurchaseOrder.total_amount).label('total')
    ).join(PurchaseOrder, PurchaseOrder.supplier_id == Supplier.id)\
     .group_by(Supplier.id)\
     .order_by(func.sum(PurchaseOrder.total_amount).desc())\
     .limit(5).all()

    return render_template('procurement/dashboard.html',
                           approved_prs=approved_prs,
                           open_pos=open_pos,
                           stats=stats,
                           top_suppliers=top_suppliers)


@procurement_bp.route('/create-po/<int:pr_id>', methods=['GET', 'POST'])
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def create_po(pr_id):
    pr = db.get_or_404(Requisition, pr_id)
    if pr.status != PRStatus.APPROVED:
        flash('Only approved PRs can be converted to POs.', 'warning')
        return redirect(url_for('procurement.dashboard'))

    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()

    if request.method == 'POST':
        supplier_id = int(request.form.get('supplier_id'))
        delivery_date_str = request.form.get('delivery_date', '')
        delivery_date = None
        if delivery_date_str:
            try:
                delivery_date = datetime.strptime(delivery_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        po = PurchaseOrder(
            po_number=_po_number(),
            requisition_id=pr.id,
            supplier_id=supplier_id,
            officer_id=current_user.id,
            status=POStatus.CREATED,
            delivery_date=delivery_date,
            delivery_address=request.form.get('delivery_address', '').strip(),
            terms=request.form.get('terms', '').strip(),
            tax_amount=float(request.form.get('tax_amount', 0)),
            discount_amount=float(request.form.get('discount_amount', 0)),
            notes=request.form.get('notes', '').strip()
        )
        db.session.add(po)
        db.session.flush()

        # Copy items from PR
        for pr_item in pr.items:
            po_item = POItem(
                po_id=po.id,
                item_name=pr_item.item_name,
                description=pr_item.description,
                quantity=pr_item.quantity,
                unit=pr_item.unit,
                unit_price=pr_item.unit_price
            )
            db.session.add(po_item)

        po.recalculate_total()
        pr.status = PRStatus.ORDERED

        # Update department budget
        if pr.department:
            pr.department.used_budget += po.total_amount

        # Notify supplier if linked to a user
        supplier = db.session.get(Supplier, supplier_id)
        if supplier and supplier.user_id:
            n = Notification(
                user_id=supplier.user_id,
                message=f'New Purchase Order {po.po_number} has been issued to you.',
                icon='bi-file-earmark-text',
                link=f'/supplier/po/{po.id}'
            )
            db.session.add(n)

        # Notify requester
        n2 = Notification(
            user_id=pr.requester_id,
            message=f'PO {po.po_number} created for your PR {pr.pr_number}.',
            icon='bi-cart-check',
            link=f'/department/pr/{pr.id}'
        )
        db.session.add(n2)

        log_action('CREATE_PO', 'PurchaseOrder', po.id,
                   after={'po_number': po.po_number, 'pr': pr.pr_number})
        db.session.commit()
        flash(f'PO {po.po_number} created successfully.', 'success')
        return redirect(url_for('procurement.po_detail', po_id=po.id))

    return render_template('procurement/create_po.html', pr=pr, suppliers=suppliers)


@procurement_bp.route('/po')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def po_list():
    status_filter = request.args.get('status', '')
    q = PurchaseOrder.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    pos = q.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template('procurement/po_list.html', pos=pos, status_filter=status_filter)


@procurement_bp.route('/po/<int:po_id>')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def po_detail(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    return render_template('procurement/po_detail.html', po=po)


@procurement_bp.route('/po/<int:po_id>/update-status', methods=['POST'])
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def update_po_status(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    new_status = request.form.get('status')
    valid_transitions = {
        POStatus.CREATED: [POStatus.SENT, POStatus.CANCELLED],
        POStatus.SENT: [POStatus.ACKNOWLEDGED, POStatus.CANCELLED],
        POStatus.ACKNOWLEDGED: [POStatus.PARTIAL, POStatus.DELIVERED],
        POStatus.PARTIAL: [POStatus.DELIVERED],
        POStatus.DELIVERED: [POStatus.INVOICED, POStatus.CLOSED],
        POStatus.INVOICED: [POStatus.CLOSED],
    }
    allowed = valid_transitions.get(po.status, [])
    if new_status not in allowed:
        flash(f'Invalid status transition from {po.status} to {new_status}.', 'danger')
        return redirect(url_for('procurement.po_detail', po_id=po_id))

    old_status = po.status
    po.status = new_status
    if new_status == POStatus.DELIVERED:
        po.delivered_at = datetime.now(timezone.utc)
    log_action('UPDATE_PO_STATUS', 'PurchaseOrder', po_id,
               before={'status': old_status}, after={'status': new_status})
    db.session.commit()
    flash(f'PO status updated to {new_status}.', 'success')
    return redirect(url_for('procurement.po_detail', po_id=po_id))


@procurement_bp.route('/po/<int:po_id>/close', methods=['POST'])
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def close_po(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    po.status = POStatus.CLOSED
    # Rate the supplier
    delivery_score = float(request.form.get('delivery_score', 5))
    quality_score = float(request.form.get('quality_score', 5))
    price_score = float(request.form.get('price_score', 5))
    comments = request.form.get('rating_comments', '').strip()
    rating = SupplierRating(
        supplier_id=po.supplier_id,
        po_id=po.id,
        rated_by_id=current_user.id,
        delivery_score=delivery_score,
        quality_score=quality_score,
        price_score=price_score,
        comments=comments
    )
    db.session.add(rating)
    po.supplier.recalculate_score()
    log_action('CLOSE_PO', 'PurchaseOrder', po_id)
    db.session.commit()
    flash(f'PO {po.po_number} closed and supplier rated.', 'success')
    return redirect(url_for('procurement.po_detail', po_id=po_id))


@procurement_bp.route('/po/<int:po_id>/pdf')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def download_po_pdf(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    pdf_bytes = generate_po_pdf(po)
    response = make_response(pdf_bytes)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=PO-{po.po_number}.pdf'
    return response


@procurement_bp.route('/po/<int:po_id>/excel')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def download_po_excel(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    excel_bytes = generate_po_excel(po)
    response = make_response(excel_bytes)
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = f'attachment; filename=PO-{po.po_number}.xlsx'
    return response


@procurement_bp.route('/po/<int:po_id>/record-receipt', methods=['POST'])
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def record_receipt(po_id):
    po = db.get_or_404(PurchaseOrder, po_id)
    receipt = GoodsReceipt(
        po_id=po_id,
        received_by_id=current_user.id,
        notes=request.form.get('notes', '').strip(),
        condition=request.form.get('condition', 'Good')
    )
    db.session.add(receipt)

    # Update delivered quantities
    for item in po.items:
        key = f'delivered_qty_{item.id}'
        if key in request.form:
            item.delivered_quantity = float(request.form[key])

    # Update PO status based on fulfillment
    total_qty = sum(i.quantity for i in po.items)
    delivered_qty = sum(i.delivered_quantity for i in po.items)
    if delivered_qty >= total_qty:
        po.status = POStatus.DELIVERED
        po.delivered_at = datetime.now(timezone.utc)
    elif delivered_qty > 0:
        po.status = POStatus.PARTIAL

    log_action('RECORD_RECEIPT', 'GoodsReceipt', None, description=f'Goods received for PO {po.po_number}')
    db.session.commit()
    flash('Goods receipt recorded.', 'success')
    return redirect(url_for('procurement.po_detail', po_id=po_id))


@procurement_bp.route('/suppliers')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def supplier_performance():
    suppliers = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).all()
    return render_template('procurement/supplier_performance.html', suppliers=suppliers)


@procurement_bp.route('/approved-prs')
@login_required
@role_required(Role.PROCUREMENT_OFFICER)
def approved_prs():
    prs = Requisition.query.filter_by(status=PRStatus.APPROVED)\
                           .order_by(Requisition.submitted_at).all()
    return render_template('procurement/approved_prs.html', prs=prs)
