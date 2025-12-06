import os
from pathlib import Path
from app import create_app, db
from models.expense import Expense

# Create application instance
app = create_app()

def init_database():
    """Initialize the database with required tables"""
    with app.app_context():
        try:
            # Create tables
            db.create_all()
            print("Database tables created successfully")
            
            # Generate initial data if needed
            expense_count = Expense.query.count()
            if expense_count < 5:
                print("Generating initial dummy expenses...")
                from app import generate_initial_dummy_expenses
                generate_initial_dummy_expenses(days=30)
                
        except Exception as e:
            print(f"Error initializing database: {e}")
            raise

def init_predictor():
    """Initialize the prediction model"""
    try:
        from models.risk_model import RiskPredictor
        
        # Create models directory if it doesn't exist
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        # Initialize predictor
        predictor = RiskPredictor(user_id=1)
        app.predictor = predictor  # Make predictor available in app context
        
        # Train with synthetic data if needed
        if not (models_dir / '1' / 'risk_classifier.joblib').exists():
            print("Training models with synthetic data...")
            predictor.train_all_models(days=180)
            print("Model training completed successfully")
            
    except Exception as e:
        print(f"Warning: Could not initialize predictor: {e}")
        app.predictor = None

if __name__ == '__main__':
    try:
        # Initialize database
        init_database()
        
        # Initialize predictor
        init_predictor()
        
        # Run the application
        print("Starting application...")
        app.run(host='0.0.0.0', port=5000, debug=True)
        
    except Exception as e:
        print(f"Error starting application: {e}")
        raise