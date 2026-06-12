"""
Technical Summarization Module
"""

import json
import logging
import re
from typing import Dict, Any
from llm_client import LLMClient

logger = logging.getLogger(__name__)


class TechnicalSummarizer:
    def __init__(self, use_openai: bool = True):
        self.llm_client = LLMClient(use_openai=use_openai)
    
    def generate_summary(self, text: str) -> Dict[str, Any]:
        if not text or len(text.strip()) < 100:
            return self._fallback_summary(text)
        
        system_prompt = "You are a technical analyst. Extract ONLY technical information. Return ONLY valid JSON."
        user_prompt = f'Analyze this text and return JSON: {{"executive": "max 250 word summary", "technical_deep_dive": ["point1", "point2", "point3"]}}\n\nText: {text[:20000]}'
        
        try:
            response = self.llm_client.call_llm(user_prompt, system_prompt, temperature=0.3)
            if response:
                clean = re.sub(r'^```json\s*|^```\s*|```$', '', response.strip())
                result = json.loads(clean)
                if "executive" in result and "technical_deep_dive" in result:
                    return result
            return self._fallback_summary(text)
        except Exception as e:
            logger.error(f"Summary error: {e}")
            return self._fallback_summary(text)
    
    def _fallback_summary(self, text: str) -> Dict[str, Any]:
        sentences = text.split('.')[:3]
        executive = '. '.join(sentences) + '.'
        return {
            "executive": executive[:500] if executive else "Technical document summary",
            "technical_deep_dive": [
                "Technical content detected in document",
                "Code or technical specifications present",
                "Review document for detailed analysis"
            ]
        }


def generate_summary(text: str, use_openai: bool = True) -> Dict[str, Any]:
    summarizer = TechnicalSummarizer(use_openai=use_openai)
    return summarizer.generate_summary(text)
