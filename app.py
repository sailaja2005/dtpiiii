import os
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from flask import (
    Flask, render_template, request, jsonify, 
    redirect, url_for, flash, session, send_file, abort
)
import requests
from sqlalchemy import func, extract, and_, or_
from sqlalchemy.orm import aliased
from werkzeug.utils import secure_filename

# Import configurations
from config import CurrentConfig
from extensions import db

# Initialize Flask application
def create_app():
    """Application factory function to create and configure the Flask app"""
    app = Flask(__name__)
    app.config.from_object(CurrentConfig)
    app.secret_key = CurrentConfig.SECRET_KEY
    
    # Set up SQLite database path
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, 'instance', 'app.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Initialize extensions
    db.init_app(app)
    
    return app

# Create the application instance
app = create_app()

# Import models after db initialization to avoid circular imports
from models.expense import Expense
from models.budget import Budget
from models.simple_risk_model import OverallRiskModel

# Import ML modules
try:
    from models.risk_model import RiskPredictor
    ML_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import ML modules: {e}")
    ML_AVAILABLE = False
    RiskPredictor = None

# Helper function to generate initial dummy expenses (defined early)
def generate_initial_dummy_expenses(user_id=1, days=30):
    """Generate initial dummy expenses for new users"""
    import random
    
    categories = CurrentConfig.CATEGORIES
    
    sample_expenses = []
    for i in range(days):
        expense_date = datetime.now() - timedelta(days=i)
        
        # Generate 0-2 expenses per day
        num_expenses = random.randint(0, 2)
        
        for _ in range(num_expenses):
            category = random.choice(categories)
            
            # Generate realistic amounts based on category
            if category == 'Food':
                amount = round(random.uniform(50, 300), 2)
            elif category == 'Travel':
                amount = round(random.uniform(100, 500), 2)
            elif category == 'Shopping':
                amount = round(random.uniform(200, 1000), 2)
            elif category == 'Bills':
                amount = round(random.uniform(500, 2000), 2)
            else:  # Others
                amount = round(random.uniform(50, 400), 2)
            
            expense = Expense(
                date=expense_date,
                amount=amount,
                category=category,
                description=f"Sample {category} expense",
                month=expense_date.strftime('%Y-%m')
            )
            sample_expenses.append(expense)
    
    # Add to database
    if sample_expenses:
        db.session.bulk_save_objects(sample_expenses)
        db.session.commit()
        print(f"Generated {len(sample_expenses)} initial dummy expenses")
    
    return len(sample_expenses)

# Create database tables if they don't exist
with app.app_context():
    db.create_all()
    
    # Auto-generate initial dummy expenses if database is empty or has < 5 expenses
    expense_count = Expense.query.count()
    if expense_count < 5:
        print(f"Database has {expense_count} expenses. Generating initial dummy expenses...")
        generate_initial_dummy_expenses(user_id=1, days=30)

# Initialize ML predictor
predictor = None
if ML_AVAILABLE and RiskPredictor:
    try:
        predictor = RiskPredictor(user_id=1)
        # Train models if they don't exist
        model_path = os.path.join('models', '1', 'risk_classifier.joblib')
        if not os.path.exists(model_path):
            print("Training ML models...")
            predictor.train_all_models(days=180)
    except Exception as e:
        print(f"Error initializing ML predictor: {e}")
        predictor = None

overall_risk_model = OverallRiskModel()

# Helper functions
def get_current_month():
    return datetime.now().strftime('%Y-%m')

def get_budget_attribute_name(category):
    """Convert category name to budget attribute name"""
    category_mapping = {
        'Food': 'food_budget',
        'Travel': 'travel_budget',
        'Shopping': 'shopping_budget',
        'Bills': 'bills_budget',
        'Other': 'others_budget'  # Note: category is 'Other' but attribute is 'others_budget'
    }
    return category_mapping.get(category, f"{category.lower()}_budget")

def get_monthly_summary():
    """Calculate monthly summary based on ACTUAL DATE, not month field.
    This ensures we recalculate from scratch every time, not add to previous values."""
    now = datetime.now()
    current_month = get_current_month()
    
    # Get start and end of current month based on actual dates
    month_start = datetime(now.year, now.month, 1).date()
    # Calculate last day of current month
    if now.month == 12:
        month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
    else:
        month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
    
    budget = Budget.query.filter_by(month=current_month).first()
    
    if not budget:
        # Create a default budget if none exists for current month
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
    
    # Get expenses for current month based on ACTUAL DATE, not month field
    # This ensures we only count expenses that actually occurred in this month
    # and recalculate from scratch every time
    expenses = Expense.query.filter(
        Expense.date >= month_start,
        Expense.date <= month_end
    ).all()
    
    # Recalculate from scratch - don't rely on month field or previous calculations
    category_totals = {}
    for category in CurrentConfig.CATEGORIES:
        category_totals[category] = sum(
            float(e.amount) for e in expenses if e.category == category
        )
    
    # Calculate total spent from scratch - sum all expenses in current month
    total_spent = sum(float(e.amount) for e in expenses)
    
    # Calculate daily average based on current day of month
    days_in_month = now.day
    daily_average = total_spent / days_in_month if days_in_month > 0 else 0
    
    # Calculate remaining budget
    remaining = float(budget.total_budget) - float(total_spent)
    
    return {
        'budget': budget,
        'total_budget': float(budget.total_budget),
        'total_spent': float(total_spent),
        'remaining': float(remaining),
        'category_totals': category_totals,
        'expense_count': len(expenses),
        'daily_average': float(daily_average)
    }

def get_spending_trend(days=30):
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # Group expenses by day
    daily_expenses = db.session.query(
        func.date(Expense.date).label('date'),
        func.sum(Expense.amount).label('total')
    ).filter(
        Expense.date >= start_date,
        Expense.date <= end_date
    ).group_by(
        func.date(Expense.date)
    ).order_by('date').all()
    
    # Create a date range for the period
    date_range = [start_date + timedelta(days=x) for x in range(days + 1)]
    
    # Create a dictionary of date: total
    # Handle both string and date objects from func.date()
    expense_dict = {}
    for expense in daily_expenses:
        if isinstance(expense.date, str):
            date_str = expense.date
        else:
            date_str = expense.date.strftime('%Y-%m-%d')
        expense_dict[date_str] = float(expense.total)
    
    # Fill in missing dates with 0
    trend_data = [{
        'date': (start_date + timedelta(days=i)).strftime('%Y-%m-%d'),
        'amount': float(expense_dict.get((start_date + timedelta(days=i)).strftime('%Y-%m-%d'), 0))
    } for i in range(days + 1)]
    
    return trend_data

# Routes
@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    # Auto-generate dummy expenses ONLY if user has < 5 expenses AND no expenses exist for current month
    # This prevents regenerating dummy expenses every time
    current_month = get_current_month()
    current_month_expense_count = Expense.query.filter_by(month=current_month).count()
    total_expense_count = Expense.query.count()
    
    if total_expense_count < 5 and current_month_expense_count == 0:
        generate_initial_dummy_expenses(user_id=1, days=30)
    
    summary = get_monthly_summary()
    
    # Get recent expenses
    recent_expenses = Expense.query.filter_by(month=get_current_month())\
        .order_by(Expense.date.desc())\
        .limit(5).all()
    
    # Get spending trend data
    trend_data = get_spending_trend(30)
    
    # Get category distribution
    category_data = [{
        'name': category,
        'amount': summary['category_totals'].get(category, 0),
        'budget': getattr(summary['budget'], get_budget_attribute_name(category))
    } for category in CurrentConfig.CATEGORIES]
    
    return render_template('dashboard.html',
                         summary=summary,
                         total_spent=summary['total_spent'],
                         budget_amount=summary['total_budget'],
                         remaining_budget=summary['remaining'],
                         current_date=datetime.now(),
                         recent_expenses=recent_expenses,
                         trend_data=json.dumps(trend_data),
                         category_data=category_data)

@app.route('/add-expense', methods=['GET', 'POST'])
def add_expense():
    if request.method == 'POST':
        try:
            # Handle expense submission
            date_str = request.form.get('date')
            amount = float(request.form.get('amount', 0))
            category = request.form.get('category')
            description = request.form.get('description', '').strip()
            
            if not all([date_str, amount > 0, category in CurrentConfig.CATEGORIES]):
                flash('Please fill in all required fields with valid values.', 'danger')
                return redirect(url_for('add_expense'))
            
            # Parse date and get month in YYYY-MM format
            expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            month = expense_date.strftime('%Y-%m')
            
            # Create new expense
            expense = Expense(
                date=expense_date,
                amount=amount,
                category=category,
                description=description,
                month=month
            )
            
            db.session.add(expense)
            db.session.commit()
            
            # Retrain ML model with actual expense data if we have enough data
            if predictor:
                all_expenses = Expense.query.order_by(Expense.date).all()
                expenses_count = len(all_expenses)
                if expenses_count >= 8:
                    try:
                        first_date = all_expenses[0].date
                        last_date = all_expenses[-1].date
                        days_covered = (last_date.date() - first_date.date()).days + 1
                        if days_covered >= 7:
                            expense_data = pd.DataFrame([{
                                'date': e.date,
                                'amount': float(e.amount),
                                'category': e.category,
                                'month': e.month
                            } for e in all_expenses])
                            app.logger.info(f"Retraining ML models after adding expense ({expenses_count} total expenses, {days_covered} days covered)...")
                            predictor.model.train_all_models_with_data(expense_data)
                            app.logger.info("ML models retrained successfully with actual data")
                    except Exception as train_error:
                        app.logger.warning(f"Model retraining failed: {train_error}")
            
            flash('Expense added successfully!', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error adding expense: {str(e)}")
            flash('An error occurred while adding the expense.', 'danger')
    
    # For GET request, show add expense form
    summary = get_monthly_summary()
    recent_expenses = Expense.query.filter_by(month=get_current_month())\
        .order_by(Expense.date.desc())\
        .limit(5).all()
    
    return render_template('add_expense.html',
                         budget=summary['budget'],
                         total_spent=summary['total_spent'],
                         recent_expenses=recent_expenses)

@app.route('/expenses', methods=['GET'])
def manage_expenses():
    # For GET request, show all expenses
    page = request.args.get('page', 1, type=int)
    per_page = CurrentConfig.ITEMS_PER_PAGE
    
    expenses = Expense.query.order_by(Expense.date.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('expenses.html', 
                         expenses=expenses,
                         categories=CurrentConfig.CATEGORIES)

@app.route('/set-budget', methods=['GET', 'POST'])
@app.route('/budget', methods=['GET', 'POST'])
def set_budget():
    current_month = get_current_month()
    budget = Budget.query.filter_by(month=current_month).first()
    
    if request.method == 'POST':
        try:
            if not budget:
                budget = Budget(month=current_month)
                db.session.add(budget)
            
            # Update budget amounts
            for category in CurrentConfig.CATEGORIES:
                budget_attr = get_budget_attribute_name(category)
                amount = float(request.form.get(budget_attr, 0))
                setattr(budget, budget_attr, amount)
            
            db.session.commit()
            flash('Budget updated successfully!', 'success')
            return redirect(url_for('set_budget'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error updating budget: {str(e)}")
            flash('An error occurred while updating the budget.', 'danger')
    
    # For GET request, show current budget
    if not budget:
        # Create default budget if none exists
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
    
    return render_template('set_budget.html', budget=budget)

@app.route('/predict')
def predict():
    try:
        # Get historical expense data
        expenses = Expense.query.all()
        
        # Always provide predictions - use fallback for low data
        if len(expenses) < 2:
            # Fallback prediction with basic calculations
            if len(expenses) == 0:
                # No expenses at all - use default values
                avg_expense = 200.0  # Default average
                weekly_avg = avg_expense * 1.5  # Assume 1.5 expenses per week
            else:
                # Calculate from available expenses
                amounts = [float(e.amount) for e in expenses]
                avg_expense = sum(amounts) / len(amounts)
                weekly_avg = avg_expense * max(len(expenses), 1) / 7  # Rough weekly average
            
            predicted_next_week_spend = weekly_avg
            predicted_next_month_spend = weekly_avg * 4
            summary = get_monthly_summary()
            now = datetime.now()
            # Compute remaining days in month
            if now.month == 12:
                month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
            else:
                month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
            remaining_days = (month_end - now.date()).days
            overall_risk = overall_risk_model.predict_label(
                total_budget=summary['total_budget'],
                total_spent=summary['total_spent'],
                remaining_days=remaining_days
            )
            risk_level = 'High' if overall_risk == 2 else ('Medium' if overall_risk == 1 else 'Low')
            
            # Generate basic advice
            advice = [
                'Using basic prediction model until enough data is collected.',
                'Add more expenses for more accurate predictions.'
            ]
            
            # Generate daily trend (7 days)
            daily_trend = [predicted_next_week_spend / 7] * 7
            
            return jsonify({
                'success': True,
                'risk_level': risk_level,
                'next_month_forecast': predicted_next_month_spend,
                'next_week_forecast': predicted_next_week_spend,
                'daily_trend': daily_trend,
                'advice': advice,
                'using_fallback': True
            })
        
        # Convert to DataFrame for ML model
        expense_data = pd.DataFrame([{
            'date': e.date,
            'amount': float(e.amount),
            'category': e.category,
            'month': e.month
        } for e in expenses])
        
        # Get predictions using ML if available, otherwise use fallback
        if predictor:
            try:
                _ = predictor.predict_risk(expense_data)  # ignore legacy label
                summary = get_monthly_summary()
                now = datetime.now()
                if now.month == 12:
                    month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
                else:
                    month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
                remaining_days = (month_end - now.date()).days
                overall_risk = overall_risk_model.predict_label(
                    total_budget=summary['total_budget'],
                    total_spent=summary['total_spent'],
                    remaining_days=remaining_days
                )
                risk_level = 'High' if overall_risk == 2 else ('Medium' if overall_risk == 1 else 'Low')
                
                try:
                    forecast = predictor.get_forecast(expense_data, horizon='month')
                    if isinstance(forecast, str):  # Error message
                        # Calculate fallback
                        amounts = [float(e.amount) for e in expenses]
                        weekly_avg = sum(amounts) / max(len(expenses), 1)
                        forecast = weekly_avg * 4
                except:
                    amounts = [float(e.amount) for e in expenses]
                    weekly_avg = sum(amounts) / max(len(expenses), 1)
                    forecast = weekly_avg * 4
                
                try:
                    daily_trend = predictor.get_daily_trend(expense_data, days_ahead=7)
                    if not isinstance(daily_trend, list):
                        amounts = [float(e.amount) for e in expenses]
                        daily_avg = sum(amounts) / max(len(expenses), 1) / 7
                        daily_trend = [daily_avg] * 7
                except:
                    amounts = [float(e.amount) for e in expenses]
                    daily_avg = sum(amounts) / max(len(expenses), 1) / 7
                    daily_trend = [daily_avg] * 7
            except Exception as ml_error:
                # ML failed, use fallback
                app.logger.warning(f"ML prediction failed, using fallback: {ml_error}")
                amounts = [float(e.amount) for e in expenses]
                weekly_avg = sum(amounts) / max(len(expenses), 1)
                summary = get_monthly_summary()
                now = datetime.now()
                if now.month == 12:
                    month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
                else:
                    month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
                remaining_days = (month_end - now.date()).days
                overall_risk = overall_risk_model.predict_label(
                    total_budget=summary['total_budget'],
                    total_spent=summary['total_spent'],
                    remaining_days=remaining_days
                )
                risk_level = 'High' if overall_risk == 2 else ('Medium' if overall_risk == 1 else 'Low')
                forecast = weekly_avg * 4
                daily_trend = [weekly_avg / 7] * 7
        else:
            # No ML predictor available, use fallback based on budget ratio
            amounts = [float(e.amount) for e in expenses]
            weekly_avg = sum(amounts) / max(len(expenses), 1)
            summary = get_monthly_summary()
            now = datetime.now()
            if now.month == 12:
                month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
            else:
                month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
            remaining_days = (month_end - now.date()).days
            overall_risk = overall_risk_model.predict_label(
                total_budget=summary['total_budget'],
                total_spent=summary['total_spent'],
                remaining_days=remaining_days
            )
            risk_level = 'High' if overall_risk == 2 else ('Medium' if overall_risk == 1 else 'Low')
            forecast = weekly_avg * 4
            daily_trend = [weekly_avg / 7] * 7
        
        # Generate advice based on predictions
        advice = []
        if risk_level.lower() == 'high':
            advice.extend([
                'Your spending is high compared to your budget.',
                'Consider reducing discretionary expenses this month.'
            ])
        elif risk_level.lower() == 'medium':
            advice.append('Your spending is within acceptable limits.')
        else:
            advice.append('Your spending is well within budget. Great job!')
        
        return jsonify({
            'success': True,
            'risk_level': risk_level,
            'next_month_forecast': float(forecast) if not isinstance(forecast, str) else 0,
            'next_week_forecast': float(forecast) / 4 if not isinstance(forecast, str) else 0,
            'daily_trend': [float(x) for x in daily_trend] if isinstance(daily_trend, list) else [0] * 7,
            'advice': advice,
            'using_fallback': not predictor
        })
        
    except Exception as e:
        app.logger.error(f"Prediction error: {str(e)}")
        # Even on error, return a fallback using budget ratio
        expenses = Expense.query.all()
        if expenses:
            amounts = [float(e.amount) for e in expenses]
            weekly_avg = sum(amounts) / max(len(amounts), 1)
        else:
            weekly_avg = 200.0
        summary = get_monthly_summary()
        total_spent = float(summary['total_spent'])
        total_budget = float(summary['total_budget']) if summary['total_budget'] else 0.0
        ratio = (total_spent / total_budget) if total_budget > 0 else 0.0
        overall_risk = overall_risk_model.predict_label(
            total_budget=summary['total_budget'],
            total_spent=summary['total_spent'],
            remaining_days=(month_end - now.date()).days if 'month_end' in locals() else 0
        )
        risk_level = 'High' if overall_risk == 2 else ('Medium' if overall_risk == 1 else 'Low')
        
        return jsonify({
            'success': True,
            'risk_level': risk_level,
            'next_month_forecast': weekly_avg * 4,
            'next_week_forecast': weekly_avg,
            'daily_trend': [weekly_avg / 7] * 7,
            'advice': ['Using basic prediction model.'],
            'using_fallback': True
        })

@app.route('/api/expenses')
def api_expenses():
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 10, type=int), 100)
    
    query = Expense.query
    
    # Filter by category if provided
    category = request.args.get('category')
    if category in CurrentConfig.CATEGORIES:
        query = query.filter_by(category=category)
    
    # Filter by date range if provided
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= start_date)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= end_date)
        except ValueError:
            pass
    
    # Sort and paginate
    expenses = query.order_by(Expense.date.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'items': [e.to_dict() for e in expenses.items],
        'page': expenses.page,
        'per_page': expenses.per_page,
        'total': expenses.total,
        'pages': expenses.pages
    })

@app.route('/generate-sample-data', methods=['POST'])
def generate_sample_data():
    """Generate sample expense data for testing predictions"""
    try:
        import random
        
        # Generate sample expenses for the last 30 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        sample_expenses = []
        current_date = start_date
        
        while current_date <= end_date:
            # Generate 0-2 expenses per day
            num_expenses = random.randint(0, 2)
            
            for _ in range(num_expenses):
                category = random.choice(CurrentConfig.CATEGORIES)
                
                # Generate realistic amounts based on category
                if category == 'Food':
                    amount = round(random.uniform(50, 300), 2)
                elif category == 'Travel':
                    amount = round(random.uniform(100, 500), 2)
                elif category == 'Shopping':
                    amount = round(random.uniform(200, 1000), 2)
                elif category == 'Bills':
                    amount = round(random.uniform(500, 2000), 2)
                else:  # Others
                    amount = round(random.uniform(50, 400), 2)
                
                expense = Expense(
                    date=current_date,
                    amount=amount,
                    category=category,
                    description=f"Sample {category} expense",
                    month=current_date.strftime('%Y-%m')
                )
                sample_expenses.append(expense)
            
            current_date += timedelta(days=1)
        
        # Add to database
        db.session.bulk_save_objects(sample_expenses)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Generated {len(sample_expenses)} sample expenses successfully!',
            'count': len(sample_expenses)
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error generating sample data: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error generating sample data: {str(e)}'
        }), 500

@app.route('/reset-data', methods=['POST'])
def reset_data():
    try:
        # Delete all expenses and budgets
        Expense.query.delete()
        Budget.query.delete()
        db.session.commit()
        
        # Recreate default budget for current month
        current_month = get_current_month()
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
        
        flash('All data has been reset successfully!', 'success')
        return jsonify({'success': True})
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error resetting data: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'An error occurred while resetting the data.'
        }), 500

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

# Context processor to make variables available to all templates
@app.context_processor
def inject_now():
    return {'now': datetime.now()}

@app.route('/export')
def export_data():
    """Export only current month expenses (data after refresh)"""
    try:
        # Get expenses for current month only (based on actual date, not month field)
        now = datetime.now()
        month_start = datetime(now.year, now.month, 1).date()
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
        else:
            month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
        
        # Get only current month expenses
        expenses = Expense.query.filter(
            Expense.date >= month_start,
            Expense.date <= month_end
        ).order_by(Expense.date.desc()).all()
        
        # Create DataFrame
        data = [{
            'Date': e.date.strftime('%Y-%m-%d'),
            'Amount': e.amount,
            'Category': e.category,
            'Description': e.description or ''
        } for e in expenses]
        
        df = pd.DataFrame(data)
        
        # Save to CSV
        filename = f'expense_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        filepath = os.path.join('static', 'exports', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False)
        
        return send_file(filepath, as_attachment=True)
    except Exception as e:
        flash(f'Error exporting data: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))

@app.route('/api/chart_data')
def api_chart_data():  
    # Get expenses for the last 6 months
    six_months_ago = datetime.now() - timedelta(days=180)
    expenses = Expense.query.filter(Expense.date >= six_months_ago).all()
    
    # Group by month
    monthly_data = {}
    for expense in expenses:
        month_year = expense.date.strftime('%b %Y')
        if month_year not in monthly_data:
            monthly_data[month_year] = 0
        monthly_data[month_year] += expense.amount
    
    # Convert to lists for chart
    months = list(monthly_data.keys())
    amounts = list(monthly_data.values())
    
    return jsonify({
        'months': months,
        'amounts': amounts
    })

@app.route('/api/categories')
def get_categories_data():
    """Get category totals for the current month (after refresh)"""
    try:
        # Get expenses for current month only (based on actual date)
        now = datetime.now()
        month_start = datetime(now.year, now.month, 1).date()
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
        else:
            month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
        
        # Get all expenses for the current month
        expenses = Expense.query.filter(
            Expense.date >= month_start,
            Expense.date <= month_end
        ).all()
        
        # Initialize categories with all possible categories set to 0
        categories = {category: 0.0 for category in CurrentConfig.CATEGORIES}
        
        # Calculate category totals
        for expense in expenses:
            if expense.category in categories:
                categories[expense.category] += float(expense.amount)
        
        # Remove categories with 0 amount
        categories = {k: round(v, 2) for k, v in categories.items() if v > 0}
        
        # If no expenses, return a sample data point
        if not categories:
            categories = {'No Data': 1.0}
            
        app.logger.info(f"Returning category data: {categories}")
        return jsonify(categories)
        
    except Exception as e:
        app.logger.error(f"Error getting categories data: {str(e)}")
        # Return sample data in case of error
        return jsonify({
            'Food': 500.0,
            'Shopping': 300.0,
            'Travel': 200.0,
            'Bills': 1000.0,
            'Others': 150.0
        })
        return jsonify({}), 500

@app.route('/api/refresh-predictions', methods=['POST'])
def refresh_predictions():
    """Refresh predictions endpoint - re-runs prediction logic and retrains model if needed"""
    try:
        # Get fresh expense data
        expenses = Expense.query.all()
        
        # Retrain model with actual data if we have enough days and transactions
        if predictor and len(expenses) >= 8:
            try:
                ordered = sorted(expenses, key=lambda e: e.date)
                first_date = ordered[0].date
                last_date = ordered[-1].date
                days_covered = (last_date.date() - first_date.date()).days + 1
                expense_data = pd.DataFrame([{
                    'date': e.date,
                    'amount': float(e.amount),
                    'category': e.category,
                    'month': e.month
                } for e in ordered])
                
                # Retrain models with actual expense data
                if days_covered >= 7:
                    app.logger.info(f"Retraining ML models with {len(expenses)} actual expenses over {days_covered} days...")
                    # Use actual expense data instead of synthetic data
                    if hasattr(predictor.model, 'train_all_models_with_data'):
                        success = predictor.model.train_all_models_with_data(expense_data)
                        if success:
                            app.logger.info("ML models retrained successfully with actual data")
                        else:
                            app.logger.warning("ML model retraining returned False")
                    else:
                        # Fallback to synthetic data if method doesn't exist
                        predictor.train_all_models(days=min(len(expenses), 180))
                        app.logger.info("ML models retrained with synthetic data (fallback)")
            except Exception as train_error:
                app.logger.warning(f"Model retraining failed, using existing model: {train_error}")
                import traceback
                app.logger.error(traceback.format_exc())
        
        # Get monthly summary
        summary = get_monthly_summary()
        
        # Get predictions (this will use the predict route logic)
        if len(expenses) < 2:
            if len(expenses) == 0:
                avg_expense = 200.0
                weekly_avg = avg_expense * 1.5
            else:
                amounts = [float(e.amount) for e in expenses]
                avg_expense = sum(amounts) / len(amounts)
                weekly_avg = avg_expense * max(len(expenses), 1) / 7
            
            predicted_next_week_spend = weekly_avg
            predicted_next_month_spend = weekly_avg * 4
            ratio = (summary['total_spent'] / summary['total_budget']) if summary['total_budget'] > 0 else 0.0
            risk_level = 'High' if ratio > 1.0 else ('Medium' if ratio > 0.7 else 'Low')
            advice = [
                'Using basic prediction model until enough data is collected.',
                'Add more expenses for more accurate predictions.'
            ]
            daily_trend = [predicted_next_week_spend / 7] * 7
            
            return jsonify({
                'success': True,
                'risk_level': risk_level,
                'next_month_forecast': predicted_next_month_spend,
                'next_week_forecast': predicted_next_week_spend,
                'daily_trend': daily_trend,
                'advice': advice,
                'summary': {
                    'total_spent': summary['total_spent'],
                    'total_budget': summary['total_budget'],
                    'remaining': summary['remaining'],
                    'expense_count': summary['expense_count']
                },
                'using_fallback': True
            })
        
        # Use ML if available
        expense_data = pd.DataFrame([{
            'date': e.date,
            'amount': float(e.amount),
            'category': e.category,
            'month': e.month
        } for e in expenses])
        
        if predictor:
            try:
                risk_level = predictor.predict_risk(expense_data)
                if isinstance(risk_level, str) and risk_level.lower() not in ['low', 'medium', 'high']:
                    ratio = (summary['total_spent'] / summary['total_budget']) if summary['total_budget'] > 0 else 0.0
                    risk_level = 'High' if ratio > 1.0 else ('Medium' if ratio > 0.7 else 'Low')
                
                try:
                    forecast = predictor.get_forecast(expense_data, horizon='month')
                    if isinstance(forecast, str):
                        amounts = [float(e.amount) for e in expenses]
                        weekly_avg = sum(amounts) / max(len(expenses), 1)
                        forecast = weekly_avg * 4
                except:
                    amounts = [float(e.amount) for e in expenses]
                    weekly_avg = sum(amounts) / max(len(expenses), 1)
                    forecast = weekly_avg * 4
                
                try:
                    daily_trend = predictor.get_daily_trend(expense_data, days_ahead=7)
                    if not isinstance(daily_trend, list):
                        amounts = [float(e.amount) for e in expenses]
                        daily_avg = sum(amounts) / max(len(expenses), 1) / 7
                        daily_trend = [daily_avg] * 7
                except:
                    amounts = [float(e.amount) for e in expenses]
                    daily_avg = sum(amounts) / max(len(expenses), 1) / 7
                    daily_trend = [daily_avg] * 7
            except Exception as ml_error:
                amounts = [float(e.amount) for e in expenses]
                weekly_avg = sum(amounts) / max(len(expenses), 1)
                ratio = (summary['total_spent'] / summary['total_budget']) if summary['total_budget'] > 0 else 0.0
                risk_level = 'High' if ratio > 1.0 else ('Medium' if ratio > 0.7 else 'Low')
                forecast = weekly_avg * 4
                daily_trend = [weekly_avg / 7] * 7
        else:
            amounts = [float(e.amount) for e in expenses]
            weekly_avg = sum(amounts) / max(len(expenses), 1)
            ratio = (summary['total_spent'] / summary['total_budget']) if summary['total_budget'] > 0 else 0.0
            risk_level = 'High' if ratio > 1.0 else ('Medium' if ratio > 0.7 else 'Low')
            forecast = weekly_avg * 4
            daily_trend = [weekly_avg / 7] * 7
        
        advice = []
        if risk_level.lower() == 'high':
            advice.extend([
                'Your spending is high compared to your budget.',
                'Consider reducing discretionary expenses this month.'
            ])
        elif risk_level.lower() == 'medium':
            advice.append('Your spending is within acceptable limits.')
        else:
            advice.append('Your spending is well within budget. Great job!')
        
        return jsonify({
            'success': True,
            'risk_level': risk_level,
            'next_month_forecast': float(forecast) if not isinstance(forecast, str) else 0,
            'next_week_forecast': float(forecast) / 4 if not isinstance(forecast, str) else 0,
            'daily_trend': [float(x) for x in daily_trend] if isinstance(daily_trend, list) else [0] * 7,
            'advice': advice,
            'summary': {
                'total_spent': summary['total_spent'],
                'total_budget': summary['total_budget'],
                'remaining': summary['remaining'],
                'expense_count': summary['expense_count']
            },
            'using_fallback': not predictor
        })
        
    except Exception as e:
        app.logger.error(f"Refresh predictions error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error refreshing predictions: {str(e)}'
        }), 500

@app.route('/api/llm-advice', methods=['POST'])
def llm_advice():
    try:
        summary = get_monthly_summary()
        now = datetime.now()
        # Compute remaining days in month
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
        else:
            month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
        remaining_days = (month_end - now.date()).days

        # Prepare category budgets and spending
        category_budgets = {
            'food': float(getattr(summary['budget'], 'food_budget', 0) or 0),
            'travel': float(getattr(summary['budget'], 'travel_budget', 0) or 0),
            'shopping': float(getattr(summary['budget'], 'shopping_budget', 0) or 0),
            'bills': float(getattr(summary['budget'], 'bills_budget', 0) or 0),
            'others': float(getattr(summary['budget'], 'others_budget', 0) or 0),
        }
        category_spending = {
            'food': float(summary['category_totals'].get('Food', 0)),
            'travel': float(summary['category_totals'].get('Travel', 0)),
            'shopping': float(summary['category_totals'].get('Shopping', 0)),
            'bills': float(summary['category_totals'].get('Bills', 0)),
            'others': float(summary['category_totals'].get('Other', 0)),
        }

        # Category health rules (not sent as separate field, but used in prompt)
        def health(spent, budget):
            if budget <= 0:
                return 'healthy'
            if spent > budget:
                return 'over_budget'
            elif spent > 0.7 * budget:
                return 'nearing_limit'
            else:
                return 'healthy'
        category_health = {
            k: health(category_spending[k], category_budgets[k])
            for k in category_budgets.keys()
        }

        # Overall risk via simple RF model
        overall_risk = overall_risk_model.predict_label(
            total_budget=summary['total_budget'],
            total_spent=summary['total_spent'],
            remaining_days=remaining_days
        )

        # Build JSON to send to LLM
        llm_input = {
            'monthly_budget': float(summary['total_budget']),
            'total_spent': float(summary['total_spent']),
            'remaining_days': int(remaining_days),
            'overall_risk': int(overall_risk),
            'category_budgets': category_budgets,
            'category_spending': category_spending,
            'category_health': category_health
        }

        # Prompt to enforce JSON response schema
        schema_text = (
            '{\n  "overall_summary": "",\n  "risk_explanation": "",\n  "category_warnings": {\n      "food": "",\n      "travel": "",\n      "shopping": "",\n      "bills": "",\n      "others": ""\n  },\n  "suggestions": ["", "", ""],\n  "action_plan": ""\n}'
        )
        prompt_text = (
            "You are a finance assistant. Read the following JSON and produce advice strictly in the JSON schema shown.\n"
            "Input JSON:\n" + json.dumps(llm_input) + "\n\n"
            "Use category budgets/spending and overall_risk (0=Safe,1=Warning,2=High Risk).\n"
            "Category health (derived): " + json.dumps(category_health) + "\n"
            "Respond ONLY with JSON in this exact schema, no extra text:\n" + schema_text
        )

        api_key = os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY') or request.headers.get('x-api-key')
        if not api_key:
            return jsonify({'success': False, 'message': 'Missing GEMINI_API_KEY/GOOGLE_API_KEY or x-api-key header'}), 400

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.0-pro:generateContent?key={api_key}"
        body = {"contents": [{"parts": [{"text": prompt_text}]}]}
        r = requests.post(url, json=body, timeout=30)
        if r.status_code != 200:
            return jsonify({'success': False, 'message': f'LLM error {r.status_code}'}), 502
        out = r.json()
        text = ''
        try:
            parts = (out.get('candidates') or [{}])[0].get('content', {}).get('parts') or []
            if parts:
                text = parts[0].get('text', '')
        except Exception:
            text = ''
        try:
            result = json.loads(text) if text else {}
        except Exception:
            result = {}
        return jsonify({'success': True, 'result': result})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/save-monthly-budget', methods=['POST'])
def save_monthly_budget():
    """Save monthly budget total"""
    try:
        data = request.get_json()
        monthly_budget = float(data.get('monthly_budget', 0))
        
        if monthly_budget <= 0:
            return jsonify({
                'success': False,
                'message': 'Budget must be greater than 0'
            }), 400
        
        current_month = get_current_month()
        budget = Budget.query.filter_by(month=current_month).first()
        
        if not budget:
            budget = Budget(month=current_month)
            db.session.add(budget)
        
        # Distribute budget across categories (default percentages)
        budget.food_budget = monthly_budget * 0.35
        budget.travel_budget = monthly_budget * 0.25
        budget.shopping_budget = monthly_budget * 0.20
        budget.bills_budget = monthly_budget * 0.15
        budget.others_budget = monthly_budget * 0.05
        
        db.session.commit()
        
        # Get updated summary
        summary = get_monthly_summary()
        
        return jsonify({
            'success': True,
            'message': 'Budget saved successfully!',
            'budget': {
                'total_budget': budget.total_budget,
                'month': budget.month
            },
            'summary': {
                'total_spent': summary['total_spent'],
                'remaining': summary['remaining'],
                'overspending': summary['total_spent'] > budget.total_budget
            }
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error saving budget: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error saving budget: {str(e)}'
        }), 500

@app.route('/api/reset-month', methods=['POST'])
def reset_month():
    """Reset all monthly data - delete all expenses for current month"""
    try:
        now = datetime.now()
        current_month = get_current_month()
        
        # Get start and end of current month based on actual dates
        month_start = datetime(now.year, now.month, 1).date()
        if now.month == 12:
            month_end = datetime(now.year + 1, 1, 1).date() - timedelta(days=1)
        else:
            month_end = datetime(now.year, now.month + 1, 1).date() - timedelta(days=1)
        
        # Delete all expenses for current month (by actual date, not month field)
        deleted_count = Expense.query.filter(
            Expense.date >= month_start,
            Expense.date <= month_end
        ).delete()
        
        db.session.commit()
        
        app.logger.info(f"Reset month: Deleted {deleted_count} expenses for {current_month}")
        
        # Get fresh summary (should all be 0 now)
        summary = get_monthly_summary()
        
        return jsonify({
            'success': True,
            'message': f'Month reset successfully. Deleted {deleted_count} expenses.',
            'total_spent': 0.0,
            'budget_amount': float(summary['total_budget']),
            'remaining_budget': float(summary['total_budget']),  # Reset to full budget
            'daily_average': 0.0,
            'expense_count': 0,
            'overspending': False,
            'category_data': [],
            'trend_data': []
        })
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error resetting month: {str(e)}")
        return jsonify({
            'success': True,
            'message': f'Error resetting month: {str(e)}'
        }), 500

@app.route('/api/hard-refresh', methods=['POST'])
def hard_refresh():
    try:
        Expense.query.delete()
        db.session.commit()
        try:
            model_path = os.path.join('models', 'saved_models', 'overall_risk_rf.joblib')
            if os.path.exists(model_path):
                os.remove(model_path)
        except Exception:
            pass
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/dashboard-summary', methods=['GET'])
def get_dashboard_summary():
    """Get dashboard summary data for AJAX updates.
    This ALWAYS recalculates from scratch based on actual dates in the current month."""
    try:
        # Force recalculation from scratch - don't cache anything
        summary = get_monthly_summary()
        trend_data = get_spending_trend(30)
        
        # Get category distribution
        category_data = [{
            'name': category,
            'amount': summary['category_totals'].get(category, 0),
            'budget': getattr(summary['budget'], get_budget_attribute_name(category))
        } for category in CurrentConfig.CATEGORIES]
        
        # Log for debugging
        app.logger.info(f"Dashboard summary - Total spent: {summary['total_spent']}, Budget: {summary['total_budget']}, Expenses: {summary['expense_count']}")
        
        return jsonify({
            'success': True,
            'total_spent': float(summary['total_spent']),
            'budget_amount': float(summary['total_budget']),
            'remaining_budget': float(summary['remaining']),
            'daily_average': float(summary['daily_average']),
            'expense_count': summary['expense_count'],
            'overspending': summary['total_spent'] > summary['total_budget'],
            'category_data': category_data,
            'trend_data': trend_data
        })
        
    except Exception as e:
        app.logger.error(f"Error getting dashboard summary: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error getting summary: {str(e)}'
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
