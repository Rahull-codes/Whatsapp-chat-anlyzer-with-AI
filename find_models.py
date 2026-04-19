import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load API key
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("❌ Error: API Key not found. Check your .env file or environment variables.")
else:
    genai.configure(api_key=api_key)

    print("\n🔍 Checking available models for your API key...\n")
    try:
        available_models = []
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"✅ Found: {m.name}")
                available_models.append(m.name)

        if not available_models:
            print("\n⚠️ No models found! Your API key might not have access to Generative AI.")
        else:
            print(f"\n✨ SUCCESS! You have {len(available_models)} models available.")
            print(f"👉 Recommended Model to use: {available_models[0]}")

    except Exception as e:
        print(f"\n❌ Error listing models: {e}")
