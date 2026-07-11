import os
from datetime import datetime, date
from app import create_app
from app.extensions import db
from app.models import User, Trek, Booking, Review

def seed_db():
    app = create_app()
    with app.app_context():
        # Ensure instance directory exists
        instance_dir = os.path.join(app.root_path, '..', 'instance')
        os.makedirs(instance_dir, exist_ok=True)

        # Drop all tables and recreate them to ensure a fresh clean state
        db.drop_all()
        db.create_all()

        print("Tables created successfully. Seeding data...")

        # Create Admin
        admin = User(
            name="Admin System",
            email="admin@trekking.com",
            role="admin",
            status="active",
            contact="0000000000"
        )
        admin.set_password("AdminPass123!")
        db.session.add(admin)

        # Create Staff
        staff_active = User(
            name="Vikas Singh",
            email="vikas@mail.com",
            role="staff",
            status="active",
            contact="9876543210"
        )
        staff_active.set_password("StaffPass123!")
        db.session.add(staff_active)

        staff_pending = User(
            name="Neha Joshi",
            email="neha@mail.com",
            role="staff",
            status="pending",
            contact="9123456780"
        )
        staff_pending.set_password("StaffPass123!")
        db.session.add(staff_pending)

        staff_blacklisted = User(
            name="Arjun Mehta",
            email="arjun@mail.com",
            role="staff",
            status="blacklisted",
            contact="9988776655"
        )
        staff_blacklisted.set_password("StaffPass123!")
        db.session.add(staff_blacklisted)

        # Create Trekkers
        trekker_amit = User(
            name="Amit Sharma",
            email="amit@mail.com",
            role="trekker",
            status="active",
            contact="8888888888"
        )
        trekker_amit.set_password("TrekkerPass123!")
        db.session.add(trekker_amit)

        trekker_priya = User(
            name="Priya Patel",
            email="priya@mail.com",
            role="trekker",
            status="active",
            contact="7777777777"
        )
        trekker_priya.set_password("TrekkerPass123!")
        db.session.add(trekker_priya)

        trekker_rahul = User(
            name="Rahul Verma",
            email="rahul@mail.com",
            role="trekker",
            status="active",
            contact="6666666666"
        )
        trekker_rahul.set_password("TrekkerPass123!")
        db.session.add(trekker_rahul)

        # Flush to get user IDs
        db.session.commit()

        # Create Treks
        t1 = Trek(
            name="Everest Base Camp",
            location="Nepal",
            difficulty="Hard",
            duration_days=12,
            available_slots=10,
            total_slots=20,
            assigned_staff_id=staff_active.id,
            status="Open",
            start_date=date(2026, 5, 20),
            end_date=date(2026, 6, 1),
            description="Embark on the ultimate adventure to the foot of the world's highest peak. Expect breathtaking scenery, rich Sherpa culture, and challenging terrain.",
            elevation_gain_m=2500,
            trail_type="Out & Back",
            map_link="https://maps.google.com/?q=Everest+Base+Camp"
        )
        db.session.add(t1)

        t2 = Trek(
            name="Roopkund Trek",
            location="Uttarakhand",
            difficulty="Moderate",
            duration_days=7,
            available_slots=14,
            total_slots=15,
            assigned_staff_id=staff_active.id,
            status="Open",
            start_date=date(2026, 6, 10),
            end_date=date(2026, 6, 17),
            description="Known as the Mystery Skeleton Lake, this high altitude trek is famous for its gorgeous alpine meadows and stunning views of Mt. Trishul.",
            elevation_gain_m=1650,
            trail_type="Loop",
            map_link="https://maps.google.com/?q=Roopkund"
        )
        db.session.add(t2)

        t3 = Trek(
            name="Kedarkantha Trek",
            location="Uttarakhand",
            difficulty="Easy",
            duration_days=6,
            available_slots=19,
            total_slots=20,
            assigned_staff_id=staff_active.id,
            status="Closed",
            start_date=date(2026, 12, 15),
            end_date=date(2026, 12, 21),
            description="One of the best winter snow treks in India. A beautiful climb through pine forests to a summit that offers a 360-degree view of Himalayan peaks.",
            elevation_gain_m=1100,
            trail_type="Loop",
            map_link="https://maps.google.com/?q=Kedarkantha"
        )
        db.session.add(t3)

        t4 = Trek(
            name="Hampta Pass",
            location="Himachal",
            difficulty="Moderate",
            duration_days=5,
            available_slots=12,
            total_slots=12,
            assigned_staff_id=None,
            status="Open",
            start_date=date(2026, 7, 20),
            end_date=date(2026, 7, 25),
            description="The classic pass crossover trek. Experience contrast from green valleys of Kullu to the stark dessert-like landscape of Spiti valley.",
            elevation_gain_m=950,
            trail_type="Point-to-Point",
            map_link="https://maps.google.com/?q=Hampta+Pass"
        )
        db.session.add(t4)

        db.session.commit()

        # Create Bookings
        b1 = Booking(
            user_id=trekker_amit.id,
            trek_id=t1.id,
            booking_date=datetime(2026, 5, 12, 10, 30),
            status="Booked"
        )
        db.session.add(b1)

        b2 = Booking(
            user_id=trekker_priya.id,
            trek_id=t2.id,
            booking_date=datetime(2026, 5, 11, 14, 20),
            status="Booked"
        )
        db.session.add(b2)

        b3 = Booking(
            user_id=trekker_rahul.id,
            trek_id=t3.id,
            booking_date=datetime(2026, 5, 10, 16, 45),
            status="Cancelled"
        )
        db.session.add(b3)

        db.session.commit()

        # Add Reviews
        r1 = Review(
            user_id=trekker_amit.id,
            trek_id=t1.id,
            rating=5,
            comment="The most challenging yet rewarding experience of my life! The view at sunrise is unmatchable."
        )
        db.session.add(r1)

        r2 = Review(
            user_id=trekker_priya.id,
            trek_id=t1.id,
            rating=4,
            comment="Amazing arrangements by the staff Vikas. Very challenging terrains, but worth every single step."
        )
        db.session.add(r2)

        r3 = Review(
            user_id=trekker_priya.id,
            trek_id=t2.id,
            rating=5,
            comment="Stunning views and clear skies! Roopkund Lake lived up to its skeleton mysteries."
        )
        db.session.add(r3)

        db.session.commit()
        print("Database seeded successfully with test records and reviews!")

if __name__ == '__main__':
    seed_db()
