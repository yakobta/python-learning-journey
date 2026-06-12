"""
Unified LLM Client - Supports OpenAI and Ollama
"""

import os
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not installed")

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    logger.warning("Requests not installed")


class LLMClient:
    def __init__(self, use_openai: bool = True, ollama_model: str = "llama3"):
        self.ollama_model = ollama_model
        self.openai_client = None
        self.use_openai = use_openai and OPENAI_AVAILABLE
        
        if self.use_openai:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                try:
                    self.openai_client = OpenAI(api_key=api_key)
                    logger.info("OpenAI client initialized")
                except Exception as e:
                    logger.error(f"OpenAI init failed: {e}")
                    self.use_openai = False
            else:
                logger.warning("No OPENAI_API_KEY found")
                self.use_openai = False
    
    def call_llm(self, prompt: str, system_prompt: str, temperature: float = 0.3) -> Optional[str]:
        for attempt in range(3):
            try:
                if self.use_openai and self.openai_client:
                    response = self.openai_client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=temperature,
                        max_tokens=1500
                    )
                    return response.choices[0].message.content
                else:
                    if not REQUESTS_AVAILABLE:
                        return None
                    full_prompt = f"{system_prompt}\n\n{prompt}"
                    response = requests.post(
                        "http://localhost:11434/api/generate",
                        json={
                            "model": self.ollama_model,
                            "prompt": full_prompt,
                            "stream": False,
                            "options": {"temperature": temperature}
                        },
                        timeout=60
                    )
                    if response.status_code == 200:
                        return response.json().get("response", "")
            except Exception as e:
                logger.error(f"Attempt {attempt + 1} failed: {e}")
        return None
    
    def is_available(self) -> bool:
        return self.use_openai and self.openai_client is not None
    
    def get_provider_info(self) -> Dict[str, Any]:
        return {"active_provider": "openai" if self.use_openai else "none", "is_available": self.is_available()}
