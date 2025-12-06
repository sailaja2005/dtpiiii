import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import joblib
import os
import warnings
from pathlib import Path
from .base_model import BaseModel

# Make TensorFlow optional
try:
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    warnings.warn(
        "TensorFlow is not installed. Some features may be limited. "
        "Install with: pip install tensorflow"
    )

from sklearn.preprocessing import MinMaxScaler

class ExpensePredictor(BaseModel):
    """LSTM model for predicting future expenses"""
    
    def __init__(self):
        super().__init__("expense_predictor")
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.look_back = 30  # Number of previous days to use for prediction
        self.model = None
        if TENSORFLOW_AVAILABLE:
            self.model = self._build_model()
            # Load model if it exists
            self.load_model()
        else:
            warnings.warn("TensorFlow is not available. Prediction features will be limited.")
    
    def _build_model(self):
        """Build the LSTM model architecture"""
        model = Sequential([
            LSTM(50, return_sequences=True, input_shape=(self.look_back, 1)),
            Dropout(0.2),
            LSTM(50, return_sequences=False),
            Dropout(0.2),
            Dense(25),
            Dense(1)
        ])
        model.compile(optimizer='adam', loss='mean_squared_error')
        return model
    
    def preprocess_data(self, df):
        """
        Prepare data for LSTM training
        Args:
            df: DataFrame with 'date' and 'amount' columns
        Returns:
            X, y: Prepared features and target for LSTM
        """
        # Ensure we have a datetime index
        df = df.set_index('date').sort_index()
        
        # Resample to daily data, forward fill missing days
        daily_expenses = df['amount'].resample('D').sum().fillna(0)
        
        # Scale the data
        scaled_data = self.scaler.fit_transform(daily_expenses.values.reshape(-1, 1))
        
        # Create sequences for LSTM
        X, y = [], []
        for i in range(len(scaled_data) - self.look_back):
            X.append(scaled_data[i:(i + self.look_back), 0])
            y.append(scaled_data[i + self.look_back, 0])
        
        return np.array(X), np.array(y)
    
    def train(self, df, epochs=20, batch_size=32):
        """
        Train the LSTM model
        Args:
            df: DataFrame with 'date' and 'amount' columns
            epochs: Number of training epochs
            batch_size: Batch size for training
        """
        X, y = self.preprocess_data(df)
        
        # Reshape input to be [samples, time steps, features]
        X = np.reshape(X, (X.shape[0], X.shape[1], 1))
        
        # Train the model
        self.model.fit(X, y, epochs=epochs, batch_size=batch_size, verbose=1)
        
        # Save the trained model and scaler
        self.save_model()
        joblib.dump(self.scaler, self.model_dir / "expense_scaler.joblib")
    
    def predict_next_month(self, df):
        """
        Predict expenses for the next 30 days
        Args:
            df: DataFrame with 'date' and 'amount' columns
        Returns:
            dict: Predicted expenses and dates
        """
        # Prepare the data
        df = df.set_index('date').sort_index()
        daily_expenses = df['amount'].resample('D').sum().fillna(0)
        
        # Scale the data
        scaled_data = self.scaler.transform(daily_expenses.values.reshape(-1, 1))
        
        # Use last 'look_back' days for prediction
        last_sequence = scaled_data[-self.look_back:]
        
        # Predict next 30 days
        predictions = []
        current_sequence = last_sequence.copy()
        
        for _ in range(30):  # Predict next 30 days
            # Reshape for prediction
            x_input = current_sequence.reshape((1, self.look_back, 1))
            
            # Make prediction
            pred = self.model.predict(x_input, verbose=0)
            
            # Store prediction
            predictions.append(pred[0, 0])
            
            # Update sequence
            current_sequence = np.append(current_sequence[1:], pred[0])
        
        # Inverse transform predictions
        predictions = self.scaler.inverse_transform(
            np.array(predictions).reshape(-1, 1)
        ).flatten()
        
        # Generate dates for predictions
        last_date = daily_expenses.index[-1]
        prediction_dates = [last_date + timedelta(days=i) for i in range(1, 31)]
        
        # Calculate total predicted expense for next month
        total_predicted = np.sum(predictions)
        
        return {
            'total_predicted': float(total_predicted),
            'daily_predictions': [
                {'date': date.strftime('%Y-%m-%d'), 'amount': float(amount)}
                for date, amount in zip(prediction_dates, predictions)
            ]
        }
    
    def save_model(self):
        """Save the model and scaler"""
        self.model.save(self.model_path)
        joblib.dump(self.scaler, self.model_dir / "expense_scaler.joblib")
    
    def load_model(self):
        """Load the model and scaler if they exist"""
        if self.model_path.exists() and (self.model_dir / "expense_scaler.joblib").exists():
            self.model = load_model(self.model_path)
            self.scaler = joblib.load(self.model_dir / "expense_scaler.joblib")
            return True
        return False
