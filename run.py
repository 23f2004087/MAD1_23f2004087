import os
from app import create_app

app = create_app()

if __name__ == '__main__':
    # Check if instance directory and database exist, if not run seeding
    db_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance')
    db_path = os.path.join(db_dir, 'trekking.db')
    
    if not os.path.exists(db_path):
        print("Database not found. Creating database and seeding default values...")
        from seed import seed_db
        seed_db()
        
    print("Starting Trekking Management Application...")
    app.run(debug=True, port=5000)
