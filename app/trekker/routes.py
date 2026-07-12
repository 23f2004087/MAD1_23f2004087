from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app.extensions import db
from app.models import User, Trek, Booking
from app.decorators import role_required

trekker_bp = Blueprint('trekker', __name__)

@trekker_bp.route('/')
@trekker_bp.route('/dashboard')
@role_required(['trekker'])
def dashboard():
    difficulty_filter = request.args.get('difficulty', 'All')
    location_filter = request.args.get('location', 'All')
    search_query = request.args.get('q', '')
    
    # Base query for treks that are Open and approved (or just status is 'Open')
    query = Trek.query.filter_by(status='Open')
    
    if difficulty_filter != 'All':
        query = query.filter_by(difficulty=difficulty_filter)
        
    if location_filter != 'All':
        query = query.filter(Trek.location.like(f"%{location_filter}%"))
        
    if search_query:
        query = query.filter(Trek.name.like(f"%{search_query}%") | Trek.location.like(f"%{search_query}%"))
        
    available_treks = query.all()
    
    # Get distinct locations for filter dropdown
    locations = [t[0] for t in db.session.query(Trek.location).distinct().all() if t[0]]
    
    # User's bookings
    my_bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).limit(5).all()
    
    return render_template(
        'trekker/dashboard.html',
        available_treks=available_treks,
        locations=locations,
        my_bookings=my_bookings,
        selected_difficulty=difficulty_filter,
        selected_location=location_filter,
        search_query=search_query
    )

@trekker_bp.route('/trek/<int:trek_id>')
@role_required(['trekker'])
def trek_details(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    # Check if already booked
    already_booked = Booking.query.filter_by(user_id=current_user.id, trek_id=trek.id, status='Booked').first() is not None
    # Fetch RSVPs / active participants
    rsvps = Booking.query.filter_by(trek_id=trek.id).filter(Booking.status.in_(['Booked', 'Completed'])).all()
    # Check if this trekker has booked this trek to enable review submission
    has_booked_record = Booking.query.filter_by(user_id=current_user.id, trek_id=trek.id).first() is not None
    
    return render_template(
        'trekker/trek_details.html',
        trek=trek,
        already_booked=already_booked,
        rsvps=rsvps,
        has_booked_record=has_booked_record
    )

@trekker_bp.route('/trek/<int:trek_id>/review', methods=['POST'])
@role_required(['trekker'])
def add_review(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment')
    
    if not rating or rating < 1 or rating > 5:
        flash("Invalid rating. Please choose 1 to 5 stars.", "danger")
        return redirect(url_for('trekker.trek_details', trek_id=trek.id))
        
    # Check eligibility (must have a booking)
    booking = Booking.query.filter_by(user_id=current_user.id, trek_id=trek.id).first()
    if not booking:
        flash("You can only review treks you have booked.", "danger")
        return redirect(url_for('trekker.trek_details', trek_id=trek.id))
        
    from app.models import Review
    existing_review = Review.query.filter_by(user_id=current_user.id, trek_id=trek.id).first()
    if existing_review:
        existing_review.rating = rating
        existing_review.comment = comment
        existing_review.created_at = datetime.utcnow()
        flash("Your review has been updated!", "success")
    else:
        new_review = Review(
            user_id=current_user.id,
            trek_id=trek.id,
            rating=rating,
            comment=comment
        )
        db.session.add(new_review)
        flash("Thank you for your review!", "success")
        
    db.session.commit()
    return redirect(url_for('trekker.trek_details', trek_id=trek.id))

@trekker_bp.route('/trek/<int:trek_id>/book', methods=['POST'])
@role_required(['trekker'])
def book_trek(trek_id):
    # Atomically lock/fetch trek (with_for_update locks the row during transactions if DB supports it)
    trek = db.session.query(Trek).filter(Trek.id == trek_id).with_for_update().first()
    
    if not trek:
        flash("Trek not found.", "danger")
        return redirect(url_for('trekker.dashboard'))
        
    # Check Booking Eligibility
    if trek.status != 'Open':
        flash("This trek is not open for bookings.", "danger")
        return redirect(url_for('trekker.trek_details', trek_id=trek.id))
        
    # Check already booked
    existing = Booking.query.filter_by(user_id=current_user.id, trek_id=trek.id, status='Booked').first()
    if existing:
        flash("You have already booked this trek.", "warning")
        return redirect(url_for('trekker.trek_details', trek_id=trek.id))
        
    # Overbooking guard
    if trek.available_slots <= 0:
        flash("Sorry, this trek is fully booked!", "danger")
        return redirect(url_for('trekker.trek_details', trek_id=trek.id))
        
    # Decrement available slots & Create Booking
    trek.available_slots -= 1
    booking = Booking(
        user_id=current_user.id,
        trek_id=trek.id,
        booking_date=datetime.utcnow(),
        status='Booked'
    )
    db.session.add(booking)
    
    try:
        db.session.commit()
        flash(f"Successfully booked your slot for {trek.name}!", "success")
    except Exception as e:
        db.session.rollback()
        flash("An error occurred during booking. Please try again.", "danger")
        
    return redirect(url_for('trekker.my_bookings'))

@trekker_bp.route('/bookings')
@role_required(['trekker'])
def my_bookings():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    return render_template('trekker/bookings.html', bookings=bookings)

@trekker_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@role_required(['trekker'])
def cancel_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    
    if booking.status != 'Booked':
        flash("This booking cannot be cancelled.", "danger")
        return redirect(url_for('trekker.my_bookings'))
        
    trek = booking.trek
    booking.status = 'Cancelled'
    trek.available_slots += 1
    
    db.session.commit()
    flash("Your booking has been cancelled successfully.", "success")
    return redirect(url_for('trekker.my_bookings'))

@trekker_bp.route('/history')
@role_required(['trekker'])
def history():
    # Fetch all completed bookings
    completed_bookings = Booking.query.filter_by(user_id=current_user.id, status='Completed').all()
    return render_template('trekker/history.html', bookings=completed_bookings)

@trekker_bp.route('/profile', methods=['GET', 'POST'])
@role_required(['trekker'])
def profile():
    if request.method == 'POST':
        name = request.form.get('name')
        contact = request.form.get('contact')
        
        if not name:
            flash("Name cannot be empty.", "danger")
            return redirect(url_for('trekker.profile'))
            
        current_user.name = name
        current_user.contact = contact
        
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for('trekker.profile'))
        
    return render_template('trekker/profile.html')
