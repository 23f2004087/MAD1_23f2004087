from flask import Blueprint, jsonify
from app.models import User, Trek, Booking

api_bp = Blueprint('api', __name__)

@api_bp.route('/treks', methods=['GET'])
def get_treks():
    treks = Trek.query.all()
    treks_list = []
    for t in treks:
        treks_list.append({
            'id': t.id,
            'name': t.name,
            'location': t.location,
            'difficulty': t.difficulty,
            'duration_days': t.duration_days,
            'available_slots': t.available_slots,
            'total_slots': t.total_slots,
            'assigned_staff_id': t.assigned_staff_id,
            'status': t.status,
            'start_date': str(t.start_date),
            'end_date': str(t.end_date)
        })
    return jsonify(treks_list)

@api_bp.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    users_list = []
    for u in users:
        users_list.append({
            'id': u.id,
            'name': u.name,
            'email': u.email,
            'role': u.role,
            'status': u.status,
            'contact': u.contact,
            'created_at': str(u.created_at)
        })
    return jsonify(users_list)

@api_bp.route('/bookings', methods=['GET'])
def get_bookings():
    bookings = Booking.query.all()
    bookings_list = []
    for b in bookings:
        bookings_list.append({
            'id': b.id,
            'user_id': b.user_id,
            'trek_id': b.trek_id,
            'booking_date': str(b.booking_date),
            'status': b.status
        })
    return jsonify(bookings_list)
