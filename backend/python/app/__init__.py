"""
ProcureSphere — Application Factory
"""
import os
import logging
from flask import Flask, render_template
from .extensions import db, login_manager, csrf
from config import config


def create_app(config_name=None):
    """Create and configure the Flask application."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')

    app = Flask(
        __name__,
        template_folder='../../../frontend/templates',
        static_folder='../../../frontend/static'
    )
    app.config.from_object(config[config_name])

    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )

    # User loader for Flask-Login
    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from .blueprints.public import public_bp
    from .blueprints.auth import auth_bp
    from .blueprints.admin import admin_bp
    from .blueprints.department import department_bp
    from .blueprints.approver import approver_bp
    from .blueprints.procurement import procurement_bp
    from .blueprints.supplier_portal import supplier_portal_bp
    from .blueprints.reports import reports_bp
    from .blueprints.api import api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(department_bp, url_prefix='/department')
    app.register_blueprint(approver_bp, url_prefix='/approver')
    app.register_blueprint(procurement_bp, url_prefix='/procurement')
    app.register_blueprint(supplier_portal_bp, url_prefix='/supplier')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(api_bp, url_prefix='/api/v1')

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('errors/500.html'), 500

    # Template context processors
    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        from .models import Notification
        unread_count = 0
        if current_user.is_authenticated:
            unread_count = current_user.unread_notifications_count
        return {
            'unread_notifications': unread_count,
            'app_name': 'ProcureSphere',
        }

    # Create tables if they don't exist
    with app.app_context():
        db.create_all()

    return app
