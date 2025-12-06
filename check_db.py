from app import app, db
from models.expense import Expense, Budget

def check_database():
    with app.app_context():
        # Check if we have any expenses
        expense_count = Expense.query.count()
        print(f"Total expenses in database: {expense_count}")
        
        # Check if we have any budgets
        budget = Budget.query.first()
        if budget:
            print(f"Monthly budget: {budget.monthly_budget}")
        else:
            print("No budget found. Creating a default budget...")
            default_budget = Budget(monthly_budget=5000.0)
            db.session.add(default_budget)
            db.session.commit()
            print("Default budget created.")
        
        # If no expenses, generate sample data
        if expense_count < 5:
            print("Not enough expenses for prediction. Generating sample data...")
            from data.generate_data import generate_sample_data
            generate_sample_data()
            print("Sample data generated.")
            print(f"Total expenses after generation: {Expense.query.count()}")

if __name__ == '__main__':
    check_database()
