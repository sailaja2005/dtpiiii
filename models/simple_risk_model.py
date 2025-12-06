import os
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

MODEL_PATH = os.path.join('models', 'saved_models', 'overall_risk_rf.joblib')


class OverallRiskModel:
    def __init__(self):
        self.model = None

    def ensure_model(self):
        if self.model:
            return True
        if os.path.exists(MODEL_PATH):
            try:
                self.model = joblib.load(MODEL_PATH)
                return True
            except Exception:
                self.model = None
        return self.train_and_save()

    def train_and_save(self, n_rows: int = 8000):
        rng = np.random.default_rng(42)
        budgets = rng.uniform(5000, 50000, size=n_rows)
        remaining_days = rng.integers(0, 31, size=n_rows)
        spent = budgets * rng.uniform(0, 1.3, size=n_rows)

        labels = []
        for b, s, d in zip(budgets, spent, remaining_days):
            if s > b:
                labels.append(2)
            elif s > 0.75 * b and d > 10:
                labels.append(2)
            elif s > 0.6 * b and d > 10:
                labels.append(1)
            elif s > 0.8 * b and d <= 7:
                labels.append(2)
            else:
                labels.append(0)

        X = np.column_stack([budgets, spent, remaining_days])
        y = np.array(labels, dtype=int)

        rf = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)
        rf.fit(X, y)
        self.model = rf
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        joblib.dump(self.model, MODEL_PATH)
        return True

    def predict_label(self, total_budget: float, total_spent: float, remaining_days: int) -> int:
        self.ensure_model()
        x = np.array([[float(total_budget or 0), float(total_spent or 0), int(remaining_days or 0)]])
        label = int(self.model.predict(x)[0])
        return label
