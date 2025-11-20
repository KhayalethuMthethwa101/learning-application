import google.generativeai as genai
import os
import json
from typing import Dict, Any
from .interfaces import LLMClient

class GeminiClient(LLMClient):
    def __init__(self):
        api_key = os.environ.get("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")
        genai.configure(api_key=api_key)
        # Using the requested preview model which should be available
        self.model = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')

    def generate_text(self, prompt: str) -> str:
        import time
        retries = 3
        for i in range(retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text
            except Exception as e:
                if "429" in str(e) and i < retries - 1:
                    wait_time = (i + 1) * 5 # Exponential-ish backoff: 5s, 10s, 15s
                    print(f"Quota exceeded. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                print(f"Error generating text: {e}")
                return ""

    def generate_json(self, prompt: str) -> Dict[str, Any]:
        import time
        retries = 3
        for i in range(retries):
            try:
                # Force JSON response by appending instruction if not present
                if "json" not in prompt.lower():
                    prompt += "\n\nReturn the result as a valid JSON object."
                
                response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
                return json.loads(response.text)
            except Exception as e:
                if "429" in str(e) and i < retries - 1:
                    wait_time = (i + 1) * 5
                    print(f"Quota exceeded. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                print(f"Error generating JSON: {e}")
                return {}
