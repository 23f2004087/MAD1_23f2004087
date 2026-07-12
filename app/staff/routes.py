from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, Trek, Booking
from app.decorators import role_required

staff_bp = Blueprint('staff', __name__)

@staff_bp.route('/')
@staff_bp.route('/dashboard')
@role_required(['staff'])
def dashboard():
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    
    total_participants = 0
    open_treks_count = 0
    for trek in assigned_treks:
        if trek.status == 'Open':
            open_treks_count += 1
        # Count only Booked or Completed participants
        active_bookings_count = Booking.query.filter_by(trek_id=trek.id).filter(Booking.status.in_(['Booked', 'Completed'])).count()
        total_participants += active_bookings_count
        
    return render_template(
        'staff/dashboard.html',
        assigned_treks=assigned_treks,
        total_participants=total_participants,
        open_treks_count=open_treks_count
    )

@staff_bp.route('/trek/<int:trek_id>', methods=['GET', 'POST'])
@role_required(['staff'])
def manage_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
    # Ownership check
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
        
    if request.method == 'POST':
        # Check if they are updating slots/status
        new_slots = request.form.get('available_slots', type=int)
        new_status = request.form.get('status')
        
        if new_slots is not None:
            if new_slots < 0:
                flash("Slots cannot be negative.", "danger")
                return redirect(url_for('staff.manage_trek', trek_id=trek.id))
            trek.available_slots = new_slots
            
        if new_status:
            trek.status = new_status
            
        db.session.commit()
        flash("Trek updated successfully.", "success")
        return redirect(url_for('staff.manage_trek', trek_id=trek.id))
        
    participants = Booking.query.filter_by(trek_id=trek.id).order_by(Booking.booking_date.desc()).all()
    return render_template('staff/manage_trek.html', trek=trek, participants=participants)

@staff_bp.route('/trek/<int:trek_id>/start', methods=['POST'])
@role_required(['staff'])
def start_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
        
    trek.status = 'Started'
    db.session.commit()
    flash("Trek has been marked as Started!", "success")
    return redirect(url_for('staff.manage_trek', trek_id=trek.id))

@staff_bp.route('/trek/<int:trek_id>/complete', methods=['POST'])
@role_required(['staff'])
def complete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
        
    trek.status = 'Completed'
    
    # Mark all active bookings for this trek as Completed
    bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').all()
    for booking in bookings:
        booking.status = 'Completed'
        
    db.session.commit()
    flash("Trek has been marked as Completed, and all active bookings have been completed!", "success")
    return redirect(url_for('staff.manage_trek', trek_id=trek.id))
