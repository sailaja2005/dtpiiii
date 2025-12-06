from .enhanced_finance_model import EnhancedFinanceModel

class RiskPredictor:
    """Wrapper for the enhanced finance model with risk prediction capabilities"""
    
    def __init__(self, user_id=1):
        """
        Initialize the risk predictor
        
        Args:
            user_id: User ID for model personalization
        """
        self.model = EnhancedFinanceModel(user_id)
    
    def preprocess_data(self, df):
        """
        Prepare data for risk prediction
        
        Args:
            df: DataFrame with expense data containing 'date' and 'amount' columns
            
        Returns:
            tuple: (X, y) features and target variable (risk level)
        """
        return self.model.prepare_risk_data(df)
    
    def train(self, df):
        """
        Train the risk prediction model
        
        Args:
            df: DataFrame with training data
            
        Returns:
            tuple: (trained_model, classification_report)
        """
        X, y = self.preprocess_data(df)
        self.model.train_risk_model(X, y)
        return self.model.risk_classifier
    
    def predict_risk(self, df):
        """
        Predict overspending risk
        
        Args:
            df: DataFrame with expense data
            
        Returns:
            str: Predicted risk level (Low/Medium/High)
        """
        return self.model.predict_risk(df)
    
    def get_forecast(self, df, horizon='week'):
        """
        Get expense forecast
        
        Args:
            df: DataFrame with expense data
            horizon: 'week' or 'month' forecast
            
        Returns:
            float: Predicted amount for the next period
        """
        return self.model.forecast_expenses(df, horizon)
    
    def get_daily_trend(self, df, days_ahead=7):
        """
        Get daily spending trend prediction
        
        Args:
            df: DataFrame with expense data
            days_ahead: Number of days to forecast (max 30)
            
        Returns:
            list: Predicted daily amounts for the next 'days_ahead' days
        """
        return self.model.predict_daily_trend(df, min(days_ahead, 30))
    
    def train_all_models(self, days=180):
        """
        Train all models (risk, forecast, time series) with synthetic data
        
        Args:
            days: Number of days of synthetic data to generate
            
        Returns:
            bool: True if training was successful
        """
        return self.model.train_all_models(days)
    
    def forecast_expenses(self, df, horizon='week'):
        """
        Alias for get_forecast for backward compatibility
        """
        return self.get_forecast(df, horizon)
