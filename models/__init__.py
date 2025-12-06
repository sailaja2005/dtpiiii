from extensions import db

# Import models to ensure they are registered with SQLAlchemy
from .expense import Expense  # noqa: E402
from .budget import Budget  # noqa: E402

# Export the models
__all__ = ['db', 'Expense', 'Budget']
