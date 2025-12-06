from datetime import datetime
from extensions import db

class Budget(db.Model):
    """Budget model for storing monthly budget information"""
    __tablename__ = 'budgets'
    
    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.String(7), unique=True, nullable=False)  # Format: YYYY-MM
    food_budget = db.Column(db.Float, default=0.0)
    travel_budget = db.Column(db.Float, default=0.0)
    shopping_budget = db.Column(db.Float, default=0.0)
    bills_budget = db.Column(db.Float, default=0.0)
    others_budget = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def total_budget(self):
        """Calculate total budget from all categories"""
        return sum([
            self.food_budget,
            self.travel_budget,
            self.shopping_budget,
            self.bills_budget,
            self.others_budget
        ])
    
    def to_dict(self):
        """Convert budget object to dictionary"""
        return {
            'id': self.id,
            'month': self.month,
            'food_budget': self.food_budget,
            'travel_budget': self.travel_budget,
            'shopping_budget': self.shopping_budget,
            'bills_budget': self.bills_budget,
            'others_budget': self.others_budget,
            'total_budget': self.total_budget,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    def __repr__(self):
        return f'<Budget {self.month}>'
