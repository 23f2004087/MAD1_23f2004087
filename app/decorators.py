from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user

def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
                
            if current_user.status == 'blacklisted':
                flash('Your account has been blacklisted.', 'danger')
                return redirect(url_for('auth.logout'))
                
            if current_user.role not in allowed_roles:
                abort(403) # Forbidden
                
            if current_user.role == 'staff' and current_user.status == 'pending':
                flash('Your account is pending admin approval.', 'warning')
                return redirect(url_for('auth.pending_approval'))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
