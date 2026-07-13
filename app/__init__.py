import os
from flask import Flask, redirect, url_for
from config import Config
from app.extensions import db, login_manager

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize Extensions
    db.init_app(app)
    login_manager.init_app(app)
    
    # User Loader
    from app.models import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register Blueprints
    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.staff.routes import staff_bp
    from app.trekker.routes import trekker_bp
    from app.api.routes import api_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    app.register_blueprint(trekker_bp, url_prefix='/trekker')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Root redirect
    @app.route('/')
    def index():
        from flask_login import current_user
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        
        if current_user.status == 'blacklisted':
            return redirect(url_for('auth.logout', reason='blacklisted'))
            
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role == 'staff':
            if current_user.status == 'pending':
                return redirect(url_for('auth.pending_approval'))
            return redirect(url_for('staff.dashboard'))
        else:
            return redirect(url_for('trekker.dashboard'))
            
    return app
