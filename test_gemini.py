import os
import google.generativeai as genai
from dotenv import load_dotenv

def test_gemini_connection():
    # Load environment variables
    load_dotenv()
    
    # Get API key from environment
    api_key = os.getenv('GEMINI_API_KEY')
    
    if not api_key or api_key == 'your-gemini-api-key-here':
        print("❌ Error: Please set your Gemini API key in the .env file")
        return False
    
    try:
        # Configure the API
        genai.configure(api_key=api_key)
        
        # Initialize the model
        model = genai.GenerativeModel('gemini-pro')
        
        # Test with a simple prompt
        response = model.generate_content("Hello, Gemini! Just testing the connection. Respond with 'Connection successful!'")
        
        print("✅ Connection successful!")
        print("🤖 Gemini says:", response.text)
        return True
        
    except Exception as e:
        print("❌ Error connecting to Gemini API:")
        print(str(e))
        return False

if __name__ == "__main__":
    test_gemini_connection()
