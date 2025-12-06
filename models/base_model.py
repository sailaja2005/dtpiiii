import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import joblib
from pathlib import Path

class BaseModel:
    """Base class for all ML models with common functionality"""
    
    def __init__(self, model_name):
        self.model = None
        self.model_dir = Path("models")
        self.model_dir.mkdir(exist_ok=True)
        self.model_path = self.model_dir / f"{model_name}.joblib"
    
    def save_model(self):
        """Save the trained model to disk"""
        joblib.dump(self.model, self.model_path)
    
    def load_model(self):
        """Load a trained model from disk"""
        if self.model_path.exists():
            self.model = joblib.load(self.model_path)
            return True
        return False
    
    def preprocess_data(self, df):
        """Preprocess the input data. To be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement preprocess_data")
    
    def train(self, X, y):
        """Train the model. To be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement train")
    
    def predict(self, X):
        """Make predictions. To be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement predict")
