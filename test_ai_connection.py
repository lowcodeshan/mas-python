#!/usr/bin/env python3
"""
Test OpenAI Connection
"""
import openai
from config import Config

def test_openai():
    print("Testing OpenAI Connection...")
    print(f"Model: {Config.OPENAI_MODEL}")
    print(f"API Key: {Config.OPENAI_API_KEY[:20]}...")
    
    try:
        client = openai.OpenAI(api_key=Config.OPENAI_API_KEY)
        
        # Test with a simple completion
        response = client.chat.completions.create(
            model=Config.OPENAI_MODEL,
            messages=[
                {"role": "user", "content": "Hello! Just testing the connection. Please respond with 'Connection successful!'"}
            ],
            max_tokens=50
        )
        
        print("✅ OpenAI Connection Successful!")
        print(f"Response: {response.choices[0].message.content}")
        
    except Exception as e:
        print(f"❌ OpenAI Connection Failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    test_openai()
