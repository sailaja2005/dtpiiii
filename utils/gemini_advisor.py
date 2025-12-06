import google.generativeai as genai
from datetime import datetime
import json
from config import Config

class GeminiFinancialAdvisor:
    """Financial advisor that uses Google's Gemini API for generating personalized advice"""
    
    def __init__(self):
        # Configure the Gemini API
        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(Config.GEMINI_MODEL)
        
        # Initialize the chat session
        self.chat = self.model.start_chat(history=[])
        
        # System prompt to guide the AI
        self.system_prompt = """
        You are a helpful financial advisor providing personalized spending advice. 
        Your goal is to help users manage their finances better by analyzing their spending patterns.
        Be concise, practical, and focus on actionable advice.
        
        When providing advice:
        1. Start with a brief summary of the user's financial situation
        2. Highlight key areas of concern or success
        3. Provide 3-5 specific, actionable recommendations
        4. End with an encouraging note
        
        Keep the response under 200 words and use simple, clear language.
        """
    
    async def get_advice(self, expense_data, budget_data, user_context=None):
        """
        Get financial advice based on user's expense and budget data
        
        Args:
            expense_data (dict): User's expense data including categories, amounts, trends
            budget_data (dict): User's budget information
            user_context (dict, optional): Additional context about the user
            
        Returns:
            dict: Generated advice and recommendations
        """
        try:
            # Prepare the prompt with user data
            prompt = self._prepare_prompt(expense_data, budget_data, user_context)
            
            # Generate response using Gemini
            response = await self.chat.send_message_async(prompt)
            
            # Extract the generated text
            advice_text = response.text
            
            # Parse the response (assuming it's in markdown format)
            return self._parse_advice(advice_text)
            
        except Exception as e:
            print(f"Error generating advice: {str(e)}")
            return self._get_fallback_advice(expense_data, budget_data)
    
    def _prepare_prompt(self, expense_data, budget_data, user_context):
        """Prepare the prompt for the Gemini model"""
        current_month = datetime.now().strftime('%B %Y')
        
        prompt = f"""
        {self.system_prompt}
        
        User's Financial Snapshot - {current_month}:
        
        1. Monthly Budget: ₹{budget_data.get('monthly_budget', 0):,.2f}
        2. Total Spent: ₹{expense_data.get('total_spent', 0):,.2f}
        3. Remaining Budget: ₹{budget_data.get('remaining_budget', 0):,.2f}
        4. Top Spending Categories:
        """
        
        # Add category-wise spending
        for category, amount in expense_data.get('categories', {}).items():
            percentage = (amount / budget_data.get('monthly_budget', 1)) * 100
            prompt += f"   - {category}: ₹{amount:,.2f} ({percentage:.1f}% of budget)\n"
        
        # Add spending trends if available
        if 'trends' in expense_data:
            prompt += "\nSpending Trends:\n"
            for trend in expense_data['trends']:
                prompt += f"- {trend}\n"
        
        # Add user context if available
        if user_context:
            prompt += "\nAdditional Context:\n"
            for key, value in user_context.items():
                prompt += f"- {key.replace('_', ' ').title()}: {value}\n"
        
        prompt += "\nPlease provide personalized financial advice based on this information."
        
        return prompt
    
    def _parse_advice(self, advice_text):
        """Parse the generated advice into a structured format"""
        # Simple parsing - can be enhanced based on your needs
        return {
            'summary': advice_text.split('\n')[0] if advice_text else "",
            'detailed_advice': advice_text,
            'key_points': [line.strip('- ') for line in advice_text.split('\n') if line.strip().startswith('-')],
            'generated_at': datetime.now().isoformat()
        }
    
    def _get_fallback_advice(self, expense_data, budget_data):
        """Provide fallback advice if Gemini API fails"""
        remaining_budget = budget_data.get('remaining_budget', 0)
        total_spent = expense_data.get('total_spent', 0)
        monthly_budget = budget_data.get('monthly_budget', 1)
        
        if remaining_budget < 0:
            advice = "You've exceeded your monthly budget. Consider reviewing your expenses in high-spend categories."
        elif (total_spent / monthly_budget) > 0.8:
            advice = "You've used over 80% of your budget. Try to limit non-essential spending for the rest of the month."
        else:
            advice = "Your spending is on track. Keep up the good work with your budgeting!"
        
        return {
            'summary': advice,
            'detailed_advice': advice + " For more personalized advice, please try again later.",
            'key_points': [
                "Review your spending regularly",
                "Set realistic budget goals",
                "Save for unexpected expenses"
            ],
            'is_fallback': True
        }
