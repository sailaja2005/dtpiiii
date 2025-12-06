from app import app, db
from models.expense import Expense
from models.budget import Budget

def create_tables():
    with app.app_context():
        # Create all database tables
        db.create_all()
        print("Database tables created successfully")

if __name__ == '__main__':
    create_tables()
