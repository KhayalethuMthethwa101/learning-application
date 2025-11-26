import os
import json
import logging
import google.generativeai as genai
from typing import Dict, Any
from .interfaces import LLMClient

logger = logging.getLogger(__name__)

class GeminiClient(LLMClient):
    def __init__(self):
        try:
            api_key = os.environ.get("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("GOOGLE_API_KEY environment variable not set")
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')
            logger.info("GeminiClient initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize GeminiClient: %s", e)
            raise

    def is_configured(self) -> bool:
        """Check if the client has a valid API key configured."""
        api_key = os.environ.get("GOOGLE_API_KEY")
        return bool(api_key)

    def generate_text(self, prompt: str) -> str:
        retries = 3
        for i in range(retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text
            except Exception as e:
                if "429" in str(e) and i < retries - 1:
                    wait_time = (i + 1) * 5
                    logger.warning("Quota exceeded, retrying in %s seconds", wait_time)
                    import time
                    time.sleep(wait_time)
                    continue
                logger.error("Error generating text: %s", e)
                return ""

    def generate_json(self, prompt: str) -> Dict[str, Any]:
        retries = 3
        for i in range(retries):
            try:
                if "json" not in prompt.lower():
                    prompt += "\n\nReturn the result as a valid JSON object."
                response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
                return json.loads(response.text)
            except Exception as e:
                if "429" in str(e) and i < retries - 1:
                    wait_time = (i + 1) * 5
                    logger.warning("Quota exceeded, retrying in %s seconds", wait_time)
                    import time
                    time.sleep(wait_time)
                    continue
                logger.error("Error generating JSON: %s", e)
                return {}
