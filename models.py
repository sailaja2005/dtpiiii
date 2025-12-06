from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
from sqlalchemy import CheckConstraint, func, extract
from sqlalchemy.orm import validates

db = SQLAlchemy()

class Budget(db.Model):
    __tablename__ = 'budgets'
    
    id = db.Column(db.Integer, primary_key=True)
    month = db.Column(db.String(7), nullable=False, unique=True)  # Format: YYYY-MM
    food_budget = db.Column(db.Float, nullable=False, default=0.0)
    travel_budget = db.Column(db.Float, nullable=False, default=0.0)
    shopping_budget = db.Column(db.Float, nullable=False, default=0.0)
    bills_budget = db.Column(db.Float, nullable=False, default=0.0)
    others_budget = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    expenses = db.relationship('Expense', backref='budget', lazy=True)
    
    # Constraints
    __table_args__ = (
        CheckConstraint("month REGEXP '^[0-9]{4}-(0[1-9]|1[0-2])$", name='valid_month_format"),
        CheckConstraint('food_budget >= 0', name='non_negative_food_budget'),
        CheckConstraint('travel_budget >= 0', name='non_negative_travel_budget'),
        CheckConstraint('shopping_budget >= 0', name='non_negative_shopping_budget'),
        CheckConstraint('bills_budget >= 0', name='non_negative_bills_budget'),
        CheckConstraint('others_budget >= 0', name='non_negative_others_budget'),
    )
    
    @property
    def total_budget(self):
        return sum([
            self.food_budget,
            self.travel_budget,
            self.shopping_budget,
            self.bills_budget,
            self.others_budget
        ])
    
    @classmethod
    def get_current_month_budget(cls):
        current_month = date.today().strftime('%Y-%m')
        return cls.query.filter_by(month=current_month).first()
    
    def to_dict(self):
        return {
            'id': self.id,
            'month': self.month,
            'food_budget': self.food_budget,
            'travel_budget': self.travel_budget,
            'shopping_budget': self.shopping_budget,
            'bills_budget': self.bills_budget,
            'others_budget': self.others_budget,
            'total_budget': self.total_budget,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=date.today)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Foreign Keys
    month = db.Column(db.String(7), db.ForeignKey('budgets.month'), nullable=False)
    
    # Constraints
    __table_args__ = (
        CheckConstraint('amount > 0', name='positive_amount'),
        CheckConstraint("category IN ('Food', 'Travel', 'Shopping', 'Bills', 'Other')", name='valid_category'),
    )
    
    @validates('month')
    def validate_month(self, key, month):
        # Ensure month is in YYYY-MM format
        try:
            datetime.strptime(month, '%Y-%m')
            return month
        except ValueError:
            raise ValueError("Month must be in YYYY-MM format")
    
    @classmethod
    def get_current_month_expenses(cls):
        current_month = date.today().strftime('%Y-%m')
        return cls.query.filter_by(month=current_month).all()
    
    @classmethod
    def get_category_totals_for_month(cls, month):
        result = db.session.query(
            cls.category,
            func.sum(cls.amount).label('total')
        ).filter_by(month=month)\
         .group_by(cls.category)\
         .all()
        
        return {row.category: row.total for row in result}
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'amount': self.amount,
            'category': self.category,
            'description': self.description,
            'month': self.month,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
