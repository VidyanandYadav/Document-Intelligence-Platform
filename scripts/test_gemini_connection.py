"""Quick test to verify the Gemini API key works with the new google-genai SDK."""
import sys, os
sys.path.insert(0, r"C:\Projects\ekis\backend")
os.chdir(r"C:\Projects\ekis")

from app.core.config import settings
from google import genai

try:
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    response = client.models.generate_content(
        model=settings.GEMINI_MODEL,
        contents="Reply with exactly: EKIS_CONNECTION_OK"
    )
    text = response.text.strip()
    print(f"Gemini response: {text}")
    if "EKIS_CONNECTION_OK" in text:
        print("SUCCESS: Gemini API key is valid and working.")
    else:
        print("WARNING: Got a response but unexpected content.")
except Exception as e:
    print(f"FAILED: {e}")
