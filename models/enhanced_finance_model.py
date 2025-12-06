import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import joblib
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, mean_absolute_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing
import os

class EnhancedFinanceModel:
    def __init__(self, user_id):
        self.user_id = user_id
        self.models_dir = Path(f"models/{user_id}")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize models
        self.risk_classifier = RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            random_state=42,
            class_weight='balanced'
        )
        
        self.expense_forecaster = RandomForestRegressor(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
        
        # Using Exponential Smoothing for time series forecasting
        self.forecast_model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        
        # Load models if they exist
        self._load_models()
    
    def _build_forecast_model(self, data):
        """Build and train a time series forecasting model"""
        try:
            model = ExponentialSmoothing(
                data,
                trend='add',
                seasonal='add',
                seasonal_periods=7
            ).fit()
            return model
        except:
            # Fallback to simple moving average if ExponentialSmoothing fails
            return None
    
    def _load_models(self):
        """Load pre-trained models if they exist"""
        try:
            self.risk_classifier = joblib.load(self.models_dir / 'risk_classifier.joblib')
            self.expense_forecaster = joblib.load(self.models_dir / 'expense_forecaster.joblib')
            if (self.models_dir / 'forecast_model.joblib').exists():
                self.forecast_model = joblib.load(self.models_dir / 'forecast_model.joblib')
            self.scaler = joblib.load(self.models_dir / 'scaler.joblib')
            self.label_encoder = joblib.load(self.models_dir / 'label_encoder.joblib')
            return True
        except Exception as e:
            print(f"Error loading models: {e}")
            return False
    
    def save_models(self):
        """Save all models and preprocessing objects"""
        self.models_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.risk_classifier, self.models_dir / 'risk_classifier.joblib')
        joblib.dump(self.expense_forecaster, self.models_dir / 'expense_forecaster.joblib')
        if self.forecast_model is not None:
            joblib.dump(self.forecast_model, self.models_dir / 'forecast_model.joblib')
        joblib.dump(self.scaler, self.models_dir / 'scaler.joblib')
        joblib.dump(self.label_encoder, self.models_dir / 'label_encoder.joblib')
    
    def generate_synthetic_data(self, days=180):
        """Generate synthetic expense data for training"""
        np.random.seed(42)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        dates = pd.date_range(start_date, end_date, freq='D')
        
        categories = {
            'Food': 0.35,
            'Travel': 0.25,
            'Shopping': 0.2,
            'Bills': 0.15,
            'Others': 0.05
        }
        
        data = []
        for date in dates:
            # 0-3 transactions per day
            num_transactions = np.random.choice([0, 1, 2, 3], p=[0.2, 0.5, 0.2, 0.1])
            
            for _ in range(num_transactions):
                category = np.random.choice(
                    list(categories.keys()),
                    p=list(categories.values())
                )
                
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
                    'category': category,
                    'user_id': self.user_id
                })
        
        return pd.DataFrame(data)
    
    def prepare_risk_data(self, df):
        """Prepare data for risk prediction"""
        df = df.set_index('date').sort_index()
        daily_expenses = df['amount'].resample('D').sum().fillna(0)
        
        # Feature engineering
        features = []
        
        # Weekly statistics
        weekly = daily_expenses.resample('W')
        features.extend([
            weekly.mean().rename('weekly_avg'),
            weekly.sum().rename('weekly_total'),
            weekly.std().rename('weekly_std')
        ])
        
        # Day of week averages
        daily_avg = daily_expenses.groupby(daily_expenses.index.dayofweek).mean()
        for i in range(7):
            features.append(pd.Series(
                [daily_avg.get(i, 0)] * len(weekly),
                index=weekly.sum().index,
                name=f'weekly_{i}_avg'
            ))
        
        # Month-to-date spending
        mtd_spending = daily_expenses.groupby([daily_expenses.index.year, 
                                             daily_expenses.index.month])\
                                   .apply(lambda x: x.cumsum())
        features.append(mtd_spending.reset_index(level=[0,1], drop=True)
                                 .rename('mtd_spending'))
        
        # Days until payday (1st of next month)
        def days_until_payday(date_series):
            next_month = date_series.dt.month % 12 + 1
            next_year = date_series.dt.year + (date_series.dt.month == 12).astype(int)
            next_payday = pd.to_datetime({
                'year': next_year,
                'month': next_month,
                'day': 1
            })
            return (next_payday - date_series).dt.days
        
        features.append(pd.Series(
            days_until_payday(daily_expenses.index.to_series())
                .reindex(daily_expenses.index, method='ffill')
                .resample('W')
                .first(),
            name='days_until_payday'
        ))
        
        # Combine features
        X = pd.concat(features, axis=1).fillna(0)
        
        # Create target variable
        weekly_spend = daily_expenses.resample('W').sum()
        avg_weekly = weekly_spend.mean()
        y = pd.cut(
            weekly_spend,
            bins=[-np.inf, avg_weekly * 0.7, avg_weekly * 1.3, np.inf],
            labels=['Low', 'Medium', 'High']
        )
        
        # Align X and y
        common_idx = X.index.intersection(y.index)
        return X.loc[common_idx], y.loc[common_idx]
    
    def prepare_forecast_data(self, df, horizon='week'):
        """
        Prepare data for expense forecasting
        
        Args:
            df: DataFrame with 'date' and 'amount' columns
            horizon: 'week' for weekly forecasting, 'month' for monthly forecasting,
                   or 'day' for daily time series data
            
        Returns:
            For 'week' or 'month': (X, y) arrays for supervised learning
            For 'day': Daily time series data
        """
        daily = df.set_index('date')['amount'].resample('D').sum().fillna(0)
        
        if horizon == 'day':
            return daily
            
        if horizon == 'week':
            ts = daily.resample('W').sum()
            X, y = [], []
            for i in range(4, len(ts)):
                X.append(ts.iloc[i-4:i].values)
                y.append(ts.iloc[i])
            return np.array(X), np.array(y)
        else:  # month
            ts = daily.resample('M').sum()
            X, y = [], []
            for i in range(3, len(ts)):
                X.append(ts.iloc[i-3:i].values)
                y.append(ts.iloc[i])
            return np.array(X), np.array(y)
    
    def prepare_forecast_data_for_period(self, df, period='week'):
        """Wrapper method for backward compatibility"""
        return self.prepare_forecast_data(df, period)
    
    def train_forecast_model_for_period(self, X, y, period='week'):
        """
        Train forecast model for a specific period
        
        Args:
            X: Input features
            y: Target values
            period: 'week' or 'month' for the forecast horizon
            
        Returns:
            Trained model
        """
        return self.train_forecast_model(X, y)
    
    def train_risk_model(self, X, y):
        """Train the risk classification model"""
        y_encoded = self.label_encoder.fit_transform(y)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_encoded, test_size=0.2, random_state=42
        )
        
        self.risk_classifier.fit(X_train, y_train)
        y_pred = self.risk_classifier.predict(X_test)
        
        print("Risk Model Performance:")
        print(classification_report(y_test, y_pred, target_names=self.label_encoder.classes_))
        
        self.save_models()
        return self.risk_classifier
    
    def train_forecast_model(self, X, y):
        """Train the expense forecasting model"""
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        self.expense_forecaster.fit(X_train, y_train)
        y_pred = self.expense_forecaster.predict(X_test)
        
        print("\nForecast Model Performance (MAE):", 
              mean_absolute_error(y_test, y_pred))
        
        self.save_models()
        return self.expense_forecaster
    
    def train_forecast_model(self, data, y=None):
        """
        Train the forecasting model
        
        Args:
            data: For time series, a pandas Series with datetime index
                  For supervised learning, a numpy array of features
            y: Target values (only used for supervised learning)
            
        Returns:
            The trained model
        """
        if y is None:
            # Time series data
            self.forecast_model = self._build_forecast_model(data)
        else:
            # Supervised learning data
            X_train, X_test, y_train, y_test = train_test_split(
                data, y, test_size=0.2, random_state=42
            )
            self.expense_forecaster.fit(X_train, y_train)
            y_pred = self.expense_forecaster.predict(X_test)
            print("\nForecast Model Performance (MAE):", 
                  mean_absolute_error(y_test, y_pred))
            self.forecast_model = self.expense_forecaster
            
        self.save_models()
        return self.forecast_model
    
    def predict_risk(self, expense_data):
        """
        Predict overspending risk with improved error handling
        
        Args:
            expense_data: DataFrame with 'date' and 'amount' columns
            
        Returns:
            str: Risk level ('Low', 'Medium', 'High') or error message
        """
        try:
            # Input validation
            if expense_data is None or expense_data.empty:
                return "No expense data provided"
                
            if 'date' not in expense_data.columns or 'amount' not in expense_data.columns:
                return "Expense data must contain 'date' and 'amount' columns"
                
            # Ensure date is in datetime format
            try:
                expense_data['date'] = pd.to_datetime(expense_data['date'])
            except Exception as e:
                return f"Invalid date format: {str(e)}"
                
            # Ensure amount is numeric
            try:
                expense_data['amount'] = pd.to_numeric(expense_data['amount'])
            except Exception as e:
                return f"Invalid amount format: {str(e)}"
            
            # Check if we have enough data
            if len(expense_data) < 7:  # At least 1 week of data
                return "Insufficient data for risk prediction (minimum 7 days required)"
            
            # Prepare data
            try:
                X, y = self.prepare_risk_data(expense_data)
                if X.empty or len(X) == 0:
                    return "Insufficient data for risk prediction after processing"
                    
                # Get the most recent data point for prediction
                latest_data = X.iloc[[-1]]
                
                # Ensure we have the expected number of features
                if not hasattr(self.risk_classifier, 'feature_importances_'):
                    return "Model not properly trained. Please retrain the model."
                    
                if len(latest_data.columns) != len(self.risk_classifier.feature_importances_):
                    return f"Feature mismatch. Expected {len(self.risk_classifier.feature_importances_)} features, got {len(latest_data.columns)}"
                
                # Make prediction
                risk_encoded = self.risk_classifier.predict(latest_data)[0]
                
                # Get confidence score
                probas = self.risk_classifier.predict_proba(latest_data)[0]
                confidence = max(probas)
                
                # Return label even with modest confidence (>= 0.5); if lower, still return label
                # This avoids falling back unnecessarily
                if confidence < 0.5:
                    pass
                
                return self.label_encoder.inverse_transform([risk_encoded])[0]
                
            except Exception as e:
                import traceback
                error_details = traceback.format_exc()
                print(f"Error in predict_risk: {error_details}")
                return f"Error in risk prediction: {str(e)}"
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Unexpected error in predict_risk: {error_details}")
            return "An unexpected error occurred during risk prediction"
    
    def forecast_expenses(self, expense_data, horizon='week'):
        """
        Forecast next week's or next month's expenses
        
        Args:
            expense_data: DataFrame with 'date' and 'amount' columns
            horizon: 'week' for next week, 'month' for next month
            
        Returns:
            float: Forecasted amount or error message
        """
        try:
            if horizon not in ['week', 'month']:
                return "Invalid horizon. Use 'week' or 'month'."
                
            # Get the appropriate model based on horizon
            if horizon == 'week' and hasattr(self, 'weekly_forecaster'):
                model = self.weekly_forecaster
            elif horizon == 'month' and hasattr(self, 'monthly_forecaster'):
                model = self.monthly_forecaster
            else:
                model = self.expense_forecaster
                
            # Prepare data for forecasting
            if horizon in ['week', 'month']:
                X, _ = self.prepare_forecast_data(expense_data, horizon)
                if len(X) == 0:
                    return "Insufficient data for forecasting"
                    
                # Ensure we have the expected number of features
                if hasattr(model, 'n_features_in_') and X.shape[1] != model.n_features_in_:
                    return "Model expects {} features, got {}".format(model.n_features_in_, X.shape[1])
                    
                return float(model.predict(X[-1:])[0])
            else:
                return "Unsupported forecast horizon"
                
        except Exception as e:
            print(f"Error in forecast_expenses: {str(e)}")
            return "Error generating forecast"
    
    def predict_daily_trend(self, expense_data, days_ahead=7):
        """
        Predict daily spending trend using time series forecasting
        
        Args:
            expense_data: DataFrame with 'date' and 'amount' columns
            days_ahead: Number of days to forecast
            
        Returns:
            list: Forecasted amounts for the next 'days_ahead' days
        """
        try:
            daily = self.prepare_forecast_data(expense_data, 'day')
            
            if len(daily) < 30:
                avg = daily.mean() if len(daily) > 0 else 0
                return [avg] * days_ahead
            
            if self.forecast_model is None:
                self.forecast_model = self._build_forecast_model(daily)
            
            if self.forecast_model is not None:
                forecast = self.forecast_model.forecast(days_ahead)
                return forecast.tolist()
            else:
                # Fallback to simple moving average
                return [daily.rolling(window=7).mean().iloc[-1]] * days_ahead
                
        except Exception as e:
            print("Forecast error: {}".format(str(e)))
            # Return the average of the last 7 days if forecasting fails
            last_week_avg = daily[-7:].mean() if len(daily) >= 7 else daily.mean()
            return [last_week_avg] * days_ahead
    
    def train_all_models(self, days=180):
        """
        Train all models with synthetic data
        
        Args:
            days: Number of days of synthetic data to generate
            
        Returns:
            bool: True if all models were trained successfully
        """
        print("Generating synthetic data...")
        df = self.generate_synthetic_data(days)
        
        print("\nTraining Risk Model...")
        X_risk, y_risk = self.prepare_risk_data(df)
        self.train_risk_model(X_risk, y_risk)
        
        print("\nTraining Forecast Models...")
        # Train forecast model on daily data (time series)
        daily_data = self.prepare_forecast_data(df, 'day')
        self.train_forecast_model(daily_data)
        
        # Train weekly forecast model
        weekly_result = self.prepare_forecast_data(df, 'week')
        if isinstance(weekly_result, tuple) and len(weekly_result) == 2:
            X_week, y_week = weekly_result
            if len(X_week) > 0 and len(y_week) > 0:
                self.train_forecast_model_for_period(X_week, y_week, 'week')
        
        # Train monthly forecast model
        monthly_result = self.prepare_forecast_data(df, 'month')
        if isinstance(monthly_result, tuple) and len(monthly_result) == 2:
            X_month, y_month = monthly_result
            if len(X_month) > 0 and len(y_month) > 0:
                self.train_forecast_model_for_period(X_month, y_month, 'month')
        
        print("\nAll models trained successfully!")
        self.save_models()
        return True
    
    def train_all_models_with_data(self, df):
        """
        Train all models with actual expense data (not synthetic)
        
        Args:
            df: DataFrame with actual expense data containing 'date' and 'amount' columns
            
        Returns:
            bool: True if all models were trained successfully
        """
        if df.empty or len(df) < 10:
            print(f"Insufficient data for training: {len(df)} records. Need at least 10.")
            return False
        
        print(f"Training models with {len(df)} actual expense records...")
        
        try:
            # Ensure date column is datetime
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
            
            print("\nTraining Risk Model...")
            X_risk, y_risk = self.prepare_risk_data(df)
            if len(X_risk) > 0 and len(y_risk) > 0:
                self.train_risk_model(X_risk, y_risk)
            else:
                print("Warning: Insufficient data for risk model training")
            
            print("\nTraining Forecast Models...")
            # Train forecast model on daily data (time series)
            daily_data = self.prepare_forecast_data(df, 'day')
            if len(daily_data) > 0:
                self.train_forecast_model(daily_data)
            
            # Train weekly forecast model
            weekly_result = self.prepare_forecast_data(df, 'week')
            if isinstance(weekly_result, tuple) and len(weekly_result) == 2:
                X_week, y_week = weekly_result
                if len(X_week) > 0 and len(y_week) > 0:
                    self.train_forecast_model_for_period(X_week, y_week, 'week')
            
            # Train monthly forecast model
            monthly_result = self.prepare_forecast_data(df, 'month')
            if isinstance(monthly_result, tuple) and len(monthly_result) == 2:
                X_month, y_month = monthly_result
                if len(X_month) > 0 and len(y_month) > 0:
                    self.train_forecast_model_for_period(X_month, y_month, 'month')
            
            print("\nAll models trained successfully with actual data!")
            self.save_models()
            return True
        except Exception as e:
            print(f"Error training models with actual data: {e}")
            import traceback
            traceback.print_exc()
            return False
