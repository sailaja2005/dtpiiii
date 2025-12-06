# Enhanced Finance Prediction System

This system provides intelligent financial predictions including risk assessment, expense forecasting, and daily spending trends using machine learning.

## Features

- **Risk Prediction**: Classifies spending risk as Low/Medium/High
- **Expense Forecasting**: Predicts next week's and next month's expenses
- **Daily Trend Analysis**: Forecasts daily spending patterns
- **Offline Operation**: No external API dependencies
- **User-specific Models**: Models are trained per user for personalized predictions

## Setup Instructions

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Initialize the System**
   Run the initialization script to set up the environment and train initial models:
   ```bash
   python init_finance_system.py
   ```
   This will:
   - Create necessary directories
   - Train the machine learning models
   - Save the models for future use

## Usage

### Basic Usage

```python
from models.risk_model import RiskPredictor
import pandas as pd

# Initialize the predictor for a user
predictor = RiskPredictor(user_id=1)

# Load your expense data (must have 'date' and 'amount' columns)
expense_data = pd.read_csv('your_expense_data.csv')

# Predict risk level
risk = predictor.predict_risk(expense_data)

# Get next week's forecast
weekly_forecast = predictor.get_forecast(expense_data, 'week')

# Get next month's forecast
monthly_forecast = predictor.get_forecast(expense_data, 'month')

# Get daily trend forecast
daily_trend = predictor.get_daily_trend(expense_data, days_ahead=7)
```

### Training with Your Data

To train the models with your own data:

```python
# Train with your data
predictor.train(expense_data)

# The models are automatically saved and will be loaded next time
```

### Running the Demo

A demonstration script is provided to showcase the system's capabilities:

```bash
python finance_demo.py
```

## Model Details

### Risk Prediction Model
- **Type**: Random Forest Classifier
- **Features**:
  - Weekly spending statistics (mean, sum, std)
  - Day-of-week average spending
  - Month-to-date spending
  - Days until next payday
- **Risk Levels**:
  - Low: < 70% of average weekly spend
  - Medium: 70-130% of average weekly spend
  - High: > 130% of average weekly spend

### Expense Forecast Model
- **Type**: Random Forest Regressor
- **Horizons**:
  - Next week's total spend
  - Next month's total spend

### Daily Trend Model
- **Type**: LSTM Neural Network
- **Input**: Last 30 days of daily spending
- **Output**: Predicted daily spending for next 7 days

## File Structure

```
models/
├── enhanced_finance_model.py  # Core model implementation
├── risk_model.py             # Wrapper for risk prediction
└── [user_id]/                # User-specific models
    ├── risk_classifier.joblib
    ├── expense_forecaster.joblib
    ├── lstm_model/
    ├── scaler.joblib
    └── label_encoder.joblib

data/                         # Directory for storing expense data
scripts/
├── init_finance_system.py    # Initialization script
└── finance_demo.py           # Demo script
```

## Notes

- The system will automatically generate synthetic data if no training data is provided
- Models are automatically saved after training
- All predictions are made offline with no external API calls
- For best results, train with at least 3 months of historical data
