from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy
db = SQLAlchemy()

def init_db():
    """Initialize the database with required tables"""
    from models.expense import Expense
    from models.budget import Budget
    from datetime import datetime
    
    db.create_all()
    
    # Create a default budget if none exists
    current_month = datetime.now().strftime('%Y-%m')
    if not Budget.query.filter_by(month=current_month).first():
        default_budget = Budget(
            month=current_month,
            food_budget=7000.00,
            travel_budget=5000.00,
            shopping_budget=4000.00,
            bills_budget=3000.00,
            others_budget=1000.00
        )
        db.session.add(default_budget)
        db.session.commit()
