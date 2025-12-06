import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from models.risk_model import RiskPredictor

def generate_sample_data(days=180):
    """Generate sample expense data for demonstration"""
    np.random.seed(42)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    dates = pd.date_range(start_date, end_date, freq='D')
    
    categories = ['Food', 'Travel', 'Shopping', 'Bills', 'Others']
    weights = [0.35, 0.25, 0.20, 0.15, 0.05]
    
    data = []
    for date in dates:
        # 0-3 transactions per day
        num_transactions = np.random.choice([0, 1, 2, 3], p=[0.2, 0.5, 0.2, 0.1])
        
        for _ in range(num_transactions):
            category = np.random.choice(categories, p=weights)
            
            # Generate amount based on category
            if category == 'Food':
                amount = round(np.random.uniform(5, 150), 2)
            elif category == 'Travel':
                amount = round(np.random.uniform(10, 200), 2)
            elif category == 'Shopping':
                amount = round(np.random.uniform(20, 500), 2)
            elif category == 'Bills':
                amount = round(np.random.uniform(50, 1000), 2)
            else:  # Others
                amount = round(np.random.uniform(5, 300), 2)
            
            data.append({
                'date': date,
                'amount': amount,
                'category': category
            })
    
    return pd.DataFrame(data)

def main():
    print("="*50)
    print("Finance System Demo")
    print("="*50)
    
    # Step 1: Generate or load your expense data
    print("\nGenerating sample expense data...")
    expense_data = generate_sample_data(days=180)
    print(f"Generated {len(expense_data)} expense records")
    
    # Step 2: Initialize the predictor
    print("\nInitializing the finance predictor...")
    predictor = RiskPredictor(user_id=1)
    
    # Step 3: Train the models (this will use synthetic data if no existing models are found)
    print("\nTraining models (this may take a few minutes)...")
    predictor.train_all_models(days=180)
    
    # Step 4: Make predictions
    print("\nMaking predictions...")
    
    try:
        # Predict risk level
        risk_level = predictor.predict_risk(expense_data)
        print("\nRisk Level: {}".format(risk_level))
        
        # Get weekly forecast
        weekly_forecast = predictor.get_forecast(expense_data, 'week')
        if isinstance(weekly_forecast, (int, float)):
            print("Next Week's Forecast: ${:.2f}".format(weekly_forecast))
        else:
            print("Weekly Forecast: {}".format(weekly_forecast))
        
        # Get monthly forecast
        monthly_forecast = predictor.get_forecast(expense_data, 'month')
        if isinstance(monthly_forecast, (int, float)):
            print("Next Month's Forecast: ${:.2f}".format(monthly_forecast))
        else:
            print("Monthly Forecast: {}".format(monthly_forecast))
        
        # Get daily trend
        print("\nNext 7 Days Forecast:")
        daily_trend = predictor.get_daily_trend(expense_data, days_ahead=7)
        if isinstance(daily_trend, list) and all(isinstance(x, (int, float)) for x in daily_trend):
            for i, amount in enumerate(daily_trend, 1):
                print("Day {}: ${:.2f}".format(i, amount))
        else:
            print("Daily Trend: {}".format(daily_trend))
            
    except Exception as e:
        print("\nError during prediction: {}".format(str(e)))
    
    print("\n" + "="*50)
    print("Demo Complete!")
    print("You can now integrate these predictions into your application.")
    print("="*50)

if __name__ == "__main__":
    main()
