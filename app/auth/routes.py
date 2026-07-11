from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('auth.login'))
            
        if user.status == 'blacklisted':
            flash('This account is blacklisted and cannot log in.', 'danger')
            return redirect(url_for('auth.login'))
            
        login_user(user, remember=remember)
        
        if user.role == 'staff' and user.status == 'pending':
            return redirect(url_for('auth.pending_approval'))
            
        return redirect(url_for('index'))
        
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        contact = request.form.get('contact')
        role = request.form.get('role')
        
        if not name or not email or not password or not confirm_password or not role:
            flash('All fields except contact are required.', 'danger')
            return redirect(url_for('auth.register'))
            
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))
            
        if role not in ['staff', 'trekker']:
            flash('Invalid role selected.', 'danger')
            return redirect(url_for('auth.register'))
            
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))
            
        status = 'pending' if role == 'staff' else 'active'
        
        new_user = User(
            name=name,
            email=email,
            role=role,
            status=status,
            contact=contact
        )
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        if role == 'staff':
            flash('Registration successful! Waiting for admin approval.', 'warning')
            return redirect(url_for('auth.login'))
        else:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
            
    return render_template('auth/register.html')

@auth_bp.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/pending-approval')
def pending_approval():
    if current_user.is_authenticated and current_user.role == 'staff' and current_user.status == 'pending':
        return render_template('auth/pending_approval.html')
    return redirect(url_for('index'))
