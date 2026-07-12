from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app.extensions import db
from app.models import User, Trek, Booking
from app.decorators import role_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/')
@admin_bp.route('/dashboard')
@role_required(['admin'])
def dashboard():
    total_treks = Trek.query.count()
    # Total Users + Staff (excluding admin)
    total_users_staff = User.query.filter(User.role != 'admin').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    
    return render_template(
        'admin/dashboard.html',
        total_treks=total_treks,
        total_users_staff=total_users_staff,
        total_staff=total_staff,
        total_bookings=total_bookings,
        recent_bookings=recent_bookings
    )

@admin_bp.route('/treks')
@role_required(['admin'])
def treks():
    search_query = request.args.get('q', '')
    if search_query:
        # Search by ID or Name
        if search_query.isdigit():
            all_treks = Trek.query.filter((Trek.id == int(search_query)) | (Trek.name.like(f"%{search_query}%"))).all()
        else:
            all_treks = Trek.query.filter(Trek.name.like(f"%{search_query}%") | Trek.location.like(f"%{search_query}%")).all()
    else:
        all_treks = Trek.query.all()
    return render_template('admin/treks.html', treks=all_treks, search_query=search_query)

@admin_bp.route('/treks/new', methods=['GET', 'POST'])
@role_required(['admin'])
def add_trek():
    staff_list = User.query.filter_by(role='staff', status='active').all()
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        duration_days = request.form.get('duration_days', type=int)
        available_slots = request.form.get('available_slots', type=int)
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        assigned_staff_id = request.form.get('assigned_staff_id', type=int)
        status = request.form.get('status', 'Pending')
        description = request.form.get('description')
        
        # Validations
        if not name or not location or not start_date_str or not end_date_str or duration_days is None or available_slots is None:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('admin.add_trek'))
            
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('admin.add_trek'))
            
        # Check available slots positive
        if available_slots < 0:
            flash('Slots cannot be negative.', 'danger')
            return redirect(url_for('admin.add_trek'))
            
        new_trek = Trek(
            name=name,
            location=location,
            difficulty=difficulty,
            duration_days=duration_days,
            available_slots=available_slots,
            total_slots=available_slots,
            assigned_staff_id=assigned_staff_id if assigned_staff_id != 0 else None,
            status=status,
            start_date=start_date,
            end_date=end_date,
            description=description
        )
        db.session.add(new_trek)
        db.session.commit()
        flash('Trek created successfully!', 'success')
        return redirect(url_for('admin.treks'))
        
    return render_template('admin/trek_form.html', trek=None, staff_list=staff_list)

@admin_bp.route('/treks/<int:trek_id>/edit', methods=['GET', 'POST'])
@role_required(['admin'])
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    staff_list = User.query.filter_by(role='staff', status='active').all()
    
    if request.method == 'POST':
        trek.name = request.form.get('name')
        trek.location = request.form.get('location')
        trek.difficulty = request.form.get('difficulty')
        trek.duration_days = request.form.get('duration_days', type=int)
        
        # We need to make sure capacity change doesn't cause negative slots
        old_total = trek.total_slots
        new_available = request.form.get('available_slots', type=int)
        if new_available is not None:
            if new_available < 0:
                flash('Slots cannot be negative.', 'danger')
                return redirect(url_for('admin.edit_trek', trek_id=trek.id))
            trek.available_slots = new_available
            trek.total_slots = new_available # reset total slots or scale it accordingly
            
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        try:
            trek.start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            trek.end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('admin.edit_trek', trek_id=trek.id))
            
        staff_id = request.form.get('assigned_staff_id', type=int)
        trek.assigned_staff_id = staff_id if staff_id != 0 else None
        trek.status = request.form.get('status')
        trek.description = request.form.get('description')
        
        db.session.commit()
        flash('Trek updated successfully!', 'success')
        return redirect(url_for('admin.treks'))
        
    return render_template('admin/trek_form.html', trek=trek, staff_list=staff_list)

@admin_bp.route('/treks/<int:trek_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash('Trek deleted successfully!', 'success')
    return redirect(url_for('admin.treks'))

@admin_bp.route('/staff', methods=['GET'])
@role_required(['admin'])
def staff():
    pending_staff = User.query.filter_by(role='staff', status='pending').all()
    approved_staff = User.query.filter_by(role='staff', status='active').all()
    blacklisted_staff = User.query.filter_by(role='staff', status='blacklisted').all()
    return render_template(
        'admin/staff.html',
        pending_staff=pending_staff,
        approved_staff=approved_staff,
        blacklisted_staff=blacklisted_staff
    )

@admin_bp.route('/staff/<int:staff_id>/approve', methods=['POST'])
@role_required(['admin'])
def approve_staff(staff_id):
    staff_member = User.query.filter_by(id=staff_id, role='staff').first_or_404()
    staff_member.status = 'active'
    db.session.commit()
    flash(f'Staff {staff_member.name} has been approved.', 'success')
    return redirect(url_for('admin.staff'))

@admin_bp.route('/staff/<int:staff_id>/blacklist', methods=['POST'])
@role_required(['admin'])
def blacklist_staff(staff_id):
    staff_member = User.query.filter_by(id=staff_id, role='staff').first_or_404()
    staff_member.status = 'blacklisted'
    # Unassign staff from their treks
    for trek in staff_member.assigned_treks:
        trek.assigned_staff_id = None
    db.session.commit()
    flash(f'Staff {staff_member.name} has been blacklisted and unassigned from treks.', 'warning')
    return redirect(url_for('admin.staff'))

@admin_bp.route('/users', methods=['GET'])
@role_required(['admin'])
def users():
    search_query = request.args.get('q', '')
    if search_query:
        if search_query.isdigit():
            all_users = User.query.filter((User.id == int(search_query)) & (User.role != 'admin')).all()
        else:
            all_users = User.query.filter((User.name.like(f"%{search_query}%") | User.email.like(f"%{search_query}%")) & (User.role != 'admin')).all()
    else:
        all_users = User.query.filter(User.role != 'admin').all()
    return render_template('admin/users.html', users=all_users, search_query=search_query)

@admin_bp.route('/users/<int:user_id>/toggle-blacklist', methods=['POST'])
@role_required(['admin'])
def toggle_user_blacklist(user_id):
    user = User.query.filter(User.id == user_id, User.role != 'admin').first_or_404()
    if user.status == 'blacklisted':
        user.status = 'active'
        flash(f'User {user.name} has been reactivated.', 'success')
    else:
        user.status = 'blacklisted'
        # Cancel all bookings of this blacklisted trekker
        if user.role == 'trekker':
            for booking in user.bookings:
                if booking.status == 'Booked':
                    booking.status = 'Cancelled'
                    # Restore available slots
                    booking.trek.available_slots += 1
        flash(f'User {user.name} has been blacklisted and their bookings cancelled.', 'warning')
    db.session.commit()
    return redirect(url_for('admin.users'))

@admin_bp.route('/bookings')
@role_required(['admin'])
def bookings():
    all_bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin/bookings.html', bookings=all_bookings)

@admin_bp.route('/staff/new', methods=['GET', 'POST'])
@role_required(['admin'])
def add_staff():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        contact = request.form.get('contact')
        
        if not name or not email or not password:
            flash('Name, Email and Password are required.', 'danger')
            return redirect(url_for('admin.add_staff'))
            
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered.', 'danger')
            return redirect(url_for('admin.add_staff'))
            
        new_staff = User(
            name=name,
            email=email,
            role='staff',
            status='active',  # Directly approved by admin
            contact=contact
        )
        new_staff.set_password(password)
        db.session.add(new_staff)
        db.session.commit()
        
        flash(f'Staff account for {name} has been created successfully.', 'success')
        return redirect(url_for('admin.staff'))
        
    return render_template('admin/staff_form.html')
