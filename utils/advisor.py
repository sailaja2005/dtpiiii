import random
from datetime import datetime

class FinancialAdvisor:
    """Rule-based financial advisor that provides personalized advice based on spending patterns"""
    
    def __init__(self):
        self.advice_templates = {
            'savings': [
                "Consider increasing your monthly savings by at least 10% of your income.",
                "You're doing great with savings! Keep it up!",
                "Try to save at least 20% of your income each month."
            ],
            'spending': [
                "Your spending is higher than average. Consider reviewing your expenses.",
                "Great job keeping your spending under control!",
                "You might want to cut back on non-essential expenses this month."
            ],
            'budget': [
                "You're on track with your budget. Well done!",
                "Consider adjusting your budget to better match your spending habits.",
                "Your budget looks good, but there's room for optimization."
            ],
            'emergency': [
                "Make sure you have at least 3-6 months of expenses in your emergency fund.",
                "Consider building a larger emergency fund for unexpected expenses.",
                "Your emergency fund is looking good. Keep contributing to it!"
            ]
        }
        
        self.tips = [
            "Track your daily expenses to identify spending patterns.",
            "Set up automatic transfers to your savings account on payday.",
            "Review your subscriptions and cancel any you don't use regularly.",
            "Cook at home more often to save on dining out expenses.",
            "Use cashback and reward programs for your regular purchases.",
            "Create a monthly budget and stick to it.",
            "Pay your credit card balance in full each month to avoid interest.",
            "Build an emergency fund that covers 3-6 months of living expenses.",
            "Invest in a retirement account for long-term financial security.",
            "Compare prices before making significant purchases.",
            "Avoid impulse purchases by implementing a 24-hour waiting period.",
            "Use public transportation or carpool to save on commuting costs.",
            "Plan your meals for the week to reduce food waste and save money.",
            "Negotiate bills like cable, internet, and phone services for better rates.",
            "Consider buying used or refurbished items instead of new ones.",
            "Set specific financial goals to stay motivated.",
            "Review your insurance policies annually to ensure you have adequate coverage.",
            "Avoid lifestyle inflation when you get a raise or bonus.",
            "Use apps to track your net worth and monitor financial progress.",
            "Diversify your investments to manage risk effectively."
        ]
    
    def get_advice(self, expense_prediction, risk_prediction):
        """
        Generate personalized financial advice based on ML model predictions
        
        Args:
            expense_prediction (dict): Output from ExpensePredictor
            risk_prediction (dict): Output from RiskPredictor
            
        Returns:
            dict: Contains advice and recommendations
        """
        try:
            risk_level = risk_prediction.get('risk_level', 'Medium')
            predicted_expense = expense_prediction.get('total_predicted', 0)
            
            # Base advice on risk level
            if risk_level == 'High':
                advice = {
                    'overview': "Your spending pattern shows a high risk of overspending this month.",
                    'recommendations': [
                        "Review and reduce discretionary spending in categories like dining out and entertainment.",
                        "Consider pausing non-essential purchases until your finances stabilize.",
                        "Set up spending alerts to monitor your expenses closely.",
                        self._get_random_advice('savings'),
                        self._get_random_advice('spending')
                    ]
                }
            elif risk_level == 'Medium':
                advice = {
                    'overview': "Your spending is within reasonable limits, but there's room for improvement.",
                    'recommendations': [
                        "Consider setting a slightly lower spending target for next month.",
                        "Look for small ways to reduce expenses in your highest spending categories.",
                        self._get_random_advice('budget'),
                        self._get_random_advice('savings')
                    ]
                }
            else:  # Low risk
                advice = {
                    'overview': "Great job! Your spending is well under control.",
                    'recommendations': [
                        "Consider increasing your savings or investment contributions.",
                        "You might want to set more ambitious financial goals.",
                        self._get_random_advice('savings'),
                        self._get_random_advice('emergency')
                    ]
                }
            
            # Add predicted expense information
            advice['predicted_expense'] = {
                'amount': predicted_expense,
                'timeframe': 'next 30 days',
                'confidence': risk_prediction.get('confidence', 0.8)
            }
            
            # Add some random tips
            advice['quick_tips'] = random.sample(self.tips, 3)
            
            return advice
            
        except Exception as e:
            # Fallback advice in case of errors
            return {
                'overview': "Here are some general financial tips:",
                'recommendations': [
                    "Track your expenses to understand your spending patterns.",
                    "Create and stick to a monthly budget.",
                    "Build an emergency fund for unexpected expenses.",
                    "Pay off high-interest debt as soon as possible.",
                    "Save at least 20% of your income each month.",
                    "Review your financial goals regularly.",
                    "Invest in your future by contributing to retirement accounts."
                ],
                'quick_tips': random.sample(self.tips, 3)
            }
    
    def _get_random_advice(self, category):
        """Get a random piece of advice from a specific category"""
        return random.choice(self.advice_templates.get(category, ["Stay on track with your financial goals!"]))
    
    def get_daily_tip(self):
        """Get a random financial tip"""
        return random.choice(self.tips)
    
    def get_monthly_review(self, month_data):
        """
        Generate a monthly financial review
        
        Args:
            month_data (dict): Monthly financial data including income, expenses, savings
            
        Returns:
            dict: Monthly review and recommendations
        """
        try:
            savings_rate = (month_data.get('savings', 0) / month_data.get('income', 1)) * 100
            
            review = {
                'month': datetime.now().strftime('%B %Y'),
                'income': month_data.get('income', 0),
                'expenses': month_data.get('expenses', 0),
                'savings': month_data.get('savings', 0),
                'savings_rate': savings_rate,
                'top_categories': month_data.get('top_categories', [])
            }
            
            # Add assessment based on savings rate
            if savings_rate >= 20:
                review['assessment'] = "Excellent! You're saving a significant portion of your income."
            elif savings_rate >= 10:
                review['assessment'] = "Good job! You're saving a healthy amount each month."
            else:
                review['assessment'] = "Consider increasing your savings rate for better financial security."
            
            # Add recommendations
            review['recommendations'] = []
            
            if len(month_data.get('top_categories', [])) > 0:
                top_category = month_data['top_categories'][0]['name']
                review['recommendations'].append(
                    f"Your highest spending category was {top_category}. "
                    f"Consider reviewing expenses in this area for potential savings."
                )
            
            if savings_rate < 20:
                review['recommendations'].append(
                    f"Aim to save at least 20% of your income. You're currently saving {savings_rate:.1f}%."
                )
            
            # Add some random tips
            review['tips'] = random.sample(self.tips, 2)
            
            return review
            
        except Exception as e:
            return {
                'error': 'Could not generate monthly review',
                'message': str(e)
            }
