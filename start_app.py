from datetime import datetime
from app import app
from extensions import db
from models.expense import Expense
from models.budget import Budget

def init_db():
    """Initialize the database and create tables"""
    with app.app_context():
        try:
            # Create all database tables
            db.create_all()
            print("Database tables created successfully")
            
            # Create a default budget if none exists
            current_month = datetime.now().strftime('%Y-%m')
            if not Budget.query.filter_by(month=current_month).first():
                budget = Budget(
                    month=current_month,
                    food_budget=7000.00,
                    travel_budget=5000.00,
                    shopping_budget=4000.00,
                    bills_budget=3000.00,
                    others_budget=1000.00
                )
                db.session.add(budget)
                db.session.commit()
                print("Default budget created successfully")
                
        except Exception as e:
            print(f"Error initializing database: {e}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    # Initialize the database
    with app.app_context():
        init_db()
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
