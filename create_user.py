from app import app, db
from models import User
from werkzeug.security import generate_password_hash

with app.app_context():
    if not User.query.first():
        admin = User(
            username="admin",
            email="admin@example.com",
            password=generate_password_hash("admin123")
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin user created!")