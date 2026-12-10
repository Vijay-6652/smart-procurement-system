"""
Public blueprint routes — home, about, how-it-works, features, contact, FAQ.
"""
from flask import render_template, request, flash, redirect, url_for
from app.extensions import db
from app.models import ContactMessage, Supplier, Requisition, PurchaseOrder, SupplierStatus
from . import public_bp


@public_bp.route('/')
def home():
    # Live stats for hero strip
    supplier_count = Supplier.query.filter_by(status=SupplierStatus.ACTIVE).count()
    po_count = PurchaseOrder.query.count()
    return render_template('public/home.html',
                           supplier_count=supplier_count,
                           po_count=po_count)


@public_bp.route('/about')
def about():
    return render_template('public/about.html')


@public_bp.route('/how-it-works')
def how_it_works():
    return render_template('public/how_it_works.html')


@public_bp.route('/features')
def features():
    return render_template('public/features.html')


@public_bp.route('/faq')
def faq():
    return render_template('public/faq.html')


@public_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        company = request.form.get('company', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        errors = []
        if not name:
            errors.append('Name is required.')
        if not email or '@' not in email:
            errors.append('Valid email required.')
        if not subject:
            errors.append('Subject is required.')
        if not message:
            errors.append('Message is required.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('public/contact.html')

        msg = ContactMessage(
            name=name, email=email, company=company,
            subject=subject, message=message
        )
        db.session.add(msg)
        db.session.commit()
        flash('Thank you for your message! We will get back to you shortly.', 'success')
        return redirect(url_for('public.contact'))

    return render_template('public/contact.html')
