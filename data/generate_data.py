import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from models.expense import Expense, Budget
from database.db import db

def generate_sample_data(num_days=180, user_id=1):
    """Generate sample expense data for testing and development"""
    
    # Categories and their weights
    categories = {
        'Food': 0.35,
        'Travel': 0.25,
        'Shopping': 0.2,
        'Bills': 0.15,
        'Others': 0.05
    }
    
    # Subcategories for more realistic data
    subcategories = {
        'Food': ['Groceries', 'Restaurant', 'Takeout', 'Coffee', 'Lunch'],
        'Travel': ['Fuel', 'Public Transport', 'Taxi', 'Parking', 'Maintenance'],
        'Shopping': ['Clothing', 'Electronics', 'Gifts', 'Home', 'Personal Care'],
        'Bills': ['Rent', 'Electricity', 'Internet', 'Phone', 'Subscriptions'],
        'Others': ['Entertainment', 'Health', 'Education', 'Gifts', 'Miscellaneous']
    }
    
    # Generate dates
    end_date = datetime.now()
    start_date = end_date - timedelta(days=num_days)
    dates = [start_date + timedelta(days=i) for i in range(num_days)]
    
    # Generate expenses
    expenses = []
    for date in dates:
        # Vary number of expenses per day (0-3)
        num_expenses = random.choices([0, 1, 2, 3], weights=[0.2, 0.5, 0.2, 0.1])[0]
        
        for _ in range(num_expenses):
            # Select category based on weights
            category = random.choices(
                list(categories.keys()),
                weights=list(categories.values())
            )[0]
            
            # Select subcategory
            subcategory = random.choice(subcategories[category])
            
            # Generate amount based on category
            if category == 'Food':
                amount = round(random.uniform(5, 150), 2)
            elif category == 'Travel':
                amount = round(random.uniform(10, 200), 2)
            elif category == 'Shopping':
                amount = round(random.uniform(20, 500), 2)
            elif category == 'Bills':
                # Bills are less frequent but larger amounts
                if random.random() < 0.1:  # 10% chance of a bill on any given day
                    amount = round(random.uniform(50, 1000), 2)
                else:
                    continue
            else:  # Others
                amount = round(random.uniform(5, 300), 2)
            
            # Add some random variation to the date/time
            expense_time = date + timedelta(
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            # Create expense
            expense = Expense(
                amount=amount,
                category=category,
                description=f"{category} expense",
                date=expense_time
            )
            expenses.append(expense)
    
    # Add to database
    try:
        db.session.bulk_save_objects(expenses)
        
        # Add a default budget if none exists
        if not Budget.query.first():
            budget = Budget(monthly_budget=5000.00)
            db.session.add(budget)
        
        db.session.commit()
        print(f"Generated {len(expenses)} sample expenses")
        return expenses
    except Exception as e:
        db.session.rollback()
        print(f"Error generating sample data: {str(e)}")
        return []

def generate_sample_csv(filename='sample_expenses.csv', num_days=365):
    """Generate a sample CSV file with expense data"""
    # Categories and their weights
    categories = {
        'Food': 0.35,
        'Travel': 0.25,
        'Shopping': 0.2,
        'Bills': 0.15,
        'Others': 0.05
    }
    
    # Subcategories for more realistic data
    subcategories = {
        'Food': ['Groceries', 'Restaurant', 'Takeout', 'Coffee', 'Lunch'],
        'Travel': ['Fuel', 'Public Transport', 'Taxi', 'Parking', 'Maintenance'],
        'Shopping': ['Clothing', 'Electronics', 'Gifts', 'Home', 'Personal Care'],
        'Bills': ['Rent', 'Electricity', 'Internet', 'Phone', 'Subscriptions'],
        'Others': ['Entertainment', 'Health', 'Education', 'Gifts', 'Miscellaneous']
    }
    
    # Generate dates
    end_date = datetime.now()
    start_date = end_date - timedelta(days=num_days)
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    # Generate data
    data = []
    for date in dates:
        # Vary number of expenses per day (0-3)
        num_expenses = random.choices([0, 1, 2, 3], weights=[0.2, 0.5, 0.2, 0.1])[0]
        
        for _ in range(num_expenses):
            # Select category based on weights
            category = random.choices(
                list(categories.keys()),
                weights=list(categories.values())
            )[0]
            
            # Select subcategory
            subcategory = random.choice(subcategories[category])
            
            # Generate amount based on category
            if category == 'Food':
                amount = round(random.uniform(5, 150), 2)
            elif category == 'Travel':
                amount = round(random.uniform(10, 200), 2)
            elif category == 'Shopping':
                amount = round(random.uniform(20, 500), 2)
            elif category == 'Bills':
                # Bills are less frequent but larger amounts
                if random.random() < 0.1:  # 10% chance of a bill on any given day
                    amount = round(random.uniform(50, 1000), 2)
                else:
                    continue
            else:  # Others
                amount = round(random.uniform(5, 300), 2)
            
            # Add some random variation to the time
            expense_time = date + timedelta(
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            data.append({
                'date': expense_time.strftime('%Y-%m-%d %H:%M:%S'),
                'amount': amount,
                'category': category,
                'subcategory': subcategory,
                'description': f"{subcategory} expense"
            })
    
    # Create DataFrame and save to CSV
    df = pd.DataFrame(data)
    df.to_csv(filename, index=False)
    print(f"Generated sample data with {len(df)} records in {filename}")
    return df

if __name__ == '__main__':
    # Generate both database entries and a CSV file
    generate_sample_data()
    generate_sample_csv()
