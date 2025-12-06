"""
Database Initialization Script for AI-Based Smart Personal Expense Tracking System

This script initializes the database, creates necessary tables, and populates them
with initial data including default categories and a sample budget.
"""

import os
import sys
from datetime import datetime, date, timedelta
import random
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).resolve().parent
sys.path.append(str(project_root))

from models import db, Budget, Expense
from config import CurrentConfig, BASE_DIR

def create_app():
    """Create and configure the Flask application."""
    from flask import Flask
    
    app = Flask(__name__)
    app.config.from_object(CurrentConfig)
    
    # Initialize extensions
    db.init_app(app)
    
    return app

def init_db():
    """Initialize the database with required tables and initial data."""
    app = create_app()
    
    with app.app_context():
        # Create database tables
        print("Creating database tables...")
        db.create_all()
        
        # Create default budget for current month if it doesn't exist
        current_month = date.today().strftime('%Y-%m')
        budget = Budget.query.filter_by(month=current_month).first()
        
        if not budget:
            print(f"Creating default budget for {current_month}...")
            budget = Budget(
                month=current_month,
                food_budget=7000.00,  # 35% of 20,000
                travel_budget=5000.00,  # 25% of 20,000
                shopping_budget=4000.00,  # 20% of 20,000
                bills_budget=3000.00,  # 15% of 20,000
                others_budget=1000.00  # 5% of 20,000
            )
            db.session.add(budget)
            db.session.commit()
            print("Default budget created successfully!")
        else:
            print(f"Budget for {current_month} already exists.")
        
        # Generate sample expenses for the current month if none exist
        if not Expense.query.first():
            print("Generating sample expense data...")
            generate_sample_expenses(budget)
            print("Sample expense data generated successfully!")
        else:
            print("Expense data already exists.")
        
        print("\nDatabase initialization completed successfully!")
        print(f"Database location: {os.path.join(BASE_DIR, 'instance', 'expense_tracker.db')}")

def generate_sample_expenses(budget):
    """Generate sample expense data for demonstration purposes."""
    categories = ['Food', 'Travel', 'Shopping', 'Bills', 'Other']
    descriptions = {
        'Food': ['Groceries', 'Restaurant', 'Snacks', 'Coffee', 'Lunch', 'Dinner'],
        'Travel': ['Fuel', 'Public Transport', 'Cab', 'Parking', 'Maintenance'],
        'Shopping': ['Clothing', 'Electronics', 'Books', 'Gifts', 'Home Goods'],
        'Bills': ['Electricity', 'Internet', 'Mobile', 'Rent', 'Insurance'],
        'Other': ['Entertainment', 'Health', 'Education', 'Gifts', 'Miscellaneous']
    }
    
    # Get the current date and first day of the current month
    today = date.today()
    first_day = today.replace(day=1)
    
    # Generate expenses for each day of the current month up to today
    current_date = first_day
    while current_date <= today:
        # Generate 0-3 random expenses per day
        num_expenses = random.randint(0, 3)
        
        for _ in range(num_expenses):
            category = random.choice(categories)
            amount = generate_realistic_amount(category)
            description = random.choice(descriptions[category])
            
            # Create expense
            expense = Expense(
                date=current_date,
                amount=amount,
                category=category,
                description=f"{description} - {current_date.strftime('%b %d')}",
                month=current_date.strftime('%Y-%m')
            )
            db.session.add(expense)
        
        # Move to the next day
        current_date += timedelta(days=1)
    
    db.session.commit()

def generate_realistic_amount(category):
    """Generate realistic expense amounts based on category."""
    ranges = {
        'Food': (50, 1500),      # 50 to 1500 per expense
        'Travel': (20, 2000),    # 20 to 2000 per expense
        'Shopping': (100, 5000), # 100 to 5000 per expense
        'Bills': (300, 10000),   # 300 to 10000 per expense
        'Other': (20, 2000)      # 20 to 2000 per expense
    }
    
    min_val, max_val = ranges.get(category, (50, 1000))
    # Round to nearest 10 for more realistic amounts
    return round(random.uniform(min_val, max_val) / 10) * 10

def reset_database():
    """Reset the database by dropping all tables and recreating them."""
    app = create_app()
    
    with app.app_context():
        print("Dropping all database tables...")
        db.drop_all()
        print("Creating fresh database tables...")
        db.create_all()
        print("Database reset successfully!")

if __name__ == '__main__':
    # Check for reset flag
    if '--reset' in sys.argv:
        confirm = input("WARNING: This will delete all data. Are you sure? (y/n): ")
        if confirm.lower() == 'y':
            reset_database()
        else:
            print("Database reset cancelled.")
            sys.exit(0)
    
    # Initialize the database
    init_db()
