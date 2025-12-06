import os
import sys
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path
import io
import sys

# Set stdout to handle UTF-8 encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add project root to path
sys.path.append(str(Path(__file__).parent))

def setup_environment():
    """Set up the environment and required directories"""
    # Create necessary directories
    models_dir = Path("models")
    data_dir = Path("data")
    
    for directory in [models_dir, data_dir]:
        directory.mkdir(exist_ok=True)
    
    print("[OK] Environment setup complete")
    return {
        'models_dir': models_dir,
        'data_dir': data_dir
    }

def initialize_models(user_id=1):
    """Initialize and train the finance models"""
    from models.risk_model import RiskPredictor
    
    print("\nInitializing finance models...")
    
    # Initialize the predictor
    predictor = RiskPredictor(user_id=user_id)
    
    # Train models with synthetic data
    print("\nTraining models with synthetic data (this may take a few minutes)...")
    predictor.train_all_models(days=180)
    
    print("\n✓ Model training complete!")
    return predictor

def test_prediction(predictor, test_data=None):
    """
    Test the trained models with sample data
    
    Args:
        predictor: Initialized RiskPredictor instance
        test_data: Optional DataFrame with test data
    """
    print("\nTesting predictions...")
    
    if test_data is None:
        # Generate test data if none provided
        test_data = pd.DataFrame({
            'date': pd.date_range(end=datetime.now(), periods=60, freq='D'),
            'amount': np.random.uniform(5, 200, 60),
            'category': np.random.choice(
                ['Food', 'Travel', 'Shopping', 'Bills', 'Others'], 
                size=60,
                p=[0.35, 0.25, 0.20, 0.15, 0.05]
            )
        })
    
    try:
        # Test risk prediction
        risk = predictor.predict_risk(test_data)
        print("\nRisk Prediction: {}".format(risk))
        
        # Test weekly forecast using get_forecast
        weekly_forecast = predictor.get_forecast(test_data, 'week')
        if isinstance(weekly_forecast, (int, float)):
            print("Next Week's Forecast: ${:.2f}".format(weekly_forecast))
        else:
            print("Weekly Forecast: {}".format(weekly_forecast))
        
        # Test monthly forecast using get_forecast
        monthly_forecast = predictor.get_forecast(test_data, 'month')
        if isinstance(monthly_forecast, (int, float)):
            print("Next Month's Forecast: ${:.2f}".format(monthly_forecast))
        else:
            print("Monthly Forecast: {}".format(monthly_forecast))
        
        # Test daily trend using get_daily_trend
        daily_trend = predictor.get_daily_trend(test_data, days_ahead=7)
        if isinstance(daily_trend, list) and all(isinstance(x, (int, float)) for x in daily_trend):
            print("\nNext 7 Days Forecast:")
            for i, amount in enumerate(daily_trend, 1):
                print("Day {}: ${:.2f}".format(i, amount))
        else:
            print("\nDaily Trend Forecast: {}".format(daily_trend))
            
    except Exception as e:
        print("\nError during prediction: {}".format(str(e)))
        import traceback
        traceback.print_exc()

def main():
    try:
        print("="*50)
        print("Finance System Initialization")
        print("="*50)
        
        # Setup environment
        dirs = setup_environment()
        
        # Initialize and train models
        predictor = initialize_models(user_id=1)
        
        # Test with sample data
        test_prediction(predictor)
        
        print("\n" + "="*50)
        print("Initialization Complete!")
        print("You can now use the finance models in your application.")
        print("="*50)
    except Exception as e:
        print(f"\nError during initialization: {str(e)}")
        print("Please check the error message above and try again.")

if __name__ == "__main__":
    main()
