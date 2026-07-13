import unittest
import os
from datetime import date
from app import create_app
from app.extensions import db
from app.models import User, Trek, Booking
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

class TrekkingAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        # Seed test data
        self.seed_test_data()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def seed_test_data(self):
        # Admin
        admin = User(name="Test Admin", email="admin@test.com", role="admin", status="active")
        admin.set_password("password")
        
        # Trekker 1 & 2
        t1 = User(name="Trekker One", email="t1@test.com", role="trekker", status="active")
        t1.set_password("password")
        
        t2 = User(name="Trekker Two", email="t2@test.com", role="trekker", status="active")
        t2.set_password("password")
        
        # Staff Approved & Pending
        s1 = User(name="Staff Approved", email="s1@test.com", role="staff", status="active")
        s1.set_password("password")
        
        s2 = User(name="Staff Pending", email="s2@test.com", role="staff", status="pending")
        s2.set_password("password")
        
        db.session.add_all([admin, t1, t2, s1, s2])
        db.session.commit()
        
        # Treks
        trek_open = Trek(
            name="Open Trek", location="Uttarakhand", difficulty="Easy",
            duration_days=5, available_slots=1, total_slots=1, status="Open",
            start_date=date(2026, 6, 1), end_date=date(2026, 6, 6)
        )
        trek_closed = Trek(
            name="Closed Trek", location="Nepal", difficulty="Hard",
            duration_days=10, available_slots=10, total_slots=10, status="Closed",
            start_date=date(2026, 7, 1), end_date=date(2026, 7, 11)
        )
        db.session.add_all([trek_open, trek_closed])
        db.session.commit()

    def login(self, email, password):
        return self.client.post('/auth/login', data=dict(
            email=email,
            password=password
        ), follow_redirects=True)

    def logout(self):
        return self.client.get('/auth/logout', follow_redirects=True)

    def test_login_logout(self):
        # Valid login
        response = self.login("t1@test.com", "password")
        self.assertIn(b"Browse Treks", response.data)
        
        # Logout
        response = self.logout()
        self.assertIn(b"Login", response.data)

    def test_role_based_access(self):
        # Trekker cannot access Admin dashboard
        self.login("t1@test.com", "password")
        response = self.client.get('/admin/dashboard')
        self.assertEqual(response.status_code, 403)
        self.logout()
        
        # Admin can access Admin dashboard
        self.login("admin@test.com", "password")
        response = self.client.get('/admin/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin Dashboard", response.data)
        self.logout()

    def test_staff_pending_gate(self):
        # Pending staff is redirected to pending page
        response = self.login("s2@test.com", "password")
        self.assertIn(b"Pending Admin Approval", response.data)
        
        # Attempting to access staff dashboard yields redirect/error
        response = self.client.get('/staff/dashboard', follow_redirects=True)
        self.assertIn(b"Pending Admin Approval", response.data)

    def test_overbooking_guard(self):
        # Trekker 1 books the only slot of Open Trek
        self.login("t1@test.com", "password")
        trek = Trek.query.filter_by(name="Open Trek").first()
        
        # Book open trek
        response = self.client.post(f'/trekker/trek/{trek.id}/book', follow_redirects=True)
        self.assertIn(b"Successfully booked your slot", response.data)
        
        # Check slot is decremented to 0
        trek = Trek.query.filter_by(name="Open Trek").first()
        self.assertEqual(trek.available_slots, 0)
        self.logout()
        
        # Trekker 2 attempts to book the same trek (slots = 0)
        self.login("t2@test.com", "password")
        response = self.client.post(f'/trekker/trek/{trek.id}/book', follow_redirects=True)
        self.assertIn(b"Sorry, this trek is fully booked", response.data)
        
        # Verify slots stay 0
        trek = Trek.query.filter_by(name="Open Trek").first()
        self.assertEqual(trek.available_slots, 0)

    def test_booking_eligibility(self):
        # Bookings only allowed if status == 'Open'
        self.login("t1@test.com", "password")
        trek_closed = Trek.query.filter_by(name="Closed Trek").first()
        
        response = self.client.post(f'/trekker/trek/{trek_closed.id}/book', follow_redirects=True)
        self.assertIn(b"This trek is not open for bookings", response.data)

    def test_api_endpoints(self):
        response = self.client.get('/api/treks')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        self.assertEqual(len(response.json), 2)
        
        response = self.client.get('/api/users')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        # 5 seeded users + 1 admin
        self.assertEqual(len(response.json), 5)

    def test_admin_creates_staff(self):
        # Admin logs in and creates staff
        self.login("admin@test.com", "password")
        response = self.client.post('/admin/staff/new', data=dict(
            name="New Admin Staff",
            email="newstaff@test.com",
            password="password",
            contact="1234567890"
        ), follow_redirects=True)
        self.assertIn(b"Staff account for New Admin Staff has been created successfully", response.data)
        
        # Verify the staff user exists in DB with active status
        user = User.query.filter_by(email="newstaff@test.com").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.role, 'staff')
        self.assertEqual(user.status, 'active')

    def test_trekker_submits_review(self):
        # Trekker 1 books open trek first
        self.login("t1@test.com", "password")
        trek = Trek.query.filter_by(name="Open Trek").first()
        self.client.post(f'/trekker/trek/{trek.id}/book', follow_redirects=True)
        
        # Trekker 1 submits a review
        response = self.client.post(f'/trekker/trek/{trek.id}/review', data=dict(
            rating=5,
            comment="Incredible open trail!"
        ), follow_redirects=True)
        self.assertIn(b"Thank you for your review", response.data)
        
        # Check review count and rating on model
        self.assertEqual(trek.average_rating, 5.0)
        self.assertEqual(len(trek.reviews), 1)

if __name__ == '__main__':
    unittest.main()
