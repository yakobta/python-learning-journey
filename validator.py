"""
Output Validation Module
"""

import logging
from typing import Tuple, Dict, Any, List

logger = logging.getLogger(__name__)


def validate_output(output: Dict[str, Any]) -> Tuple[bool, str]:
    """Validate the complete output structure"""
    if not isinstance(output, dict):
        return False, f"Output must be a dictionary"
    
    required_fields = ["summary", "quiz", "metadata"]
    for field in required_fields:
        if field not in output:
            return False, f"Missing field: {field}"
    
    # Validate summary
    if "executive" not in output["summary"]:
        return False, "Summary missing executive field"
    if "technical_deep_dive" not in output["summary"]:
        return False, "Summary missing technical_deep_dive field"
    
    # Validate quiz
    if not isinstance(output["quiz"], list):
        return False, "Quiz must be a list"
    if len(output["quiz"]) != 5:
        logger.warning(f"Expected 5 questions, got {len(output['quiz'])}")
    
    # Validate metadata
    if "page_count" not in output["metadata"]:
        return False, "Metadata missing page_count"
    if "technical_density" not in output["metadata"]:
        return False, "Metadata missing technical_density"
    
    return True, ""


def fix_output(output: Dict[str, Any]) -> Dict[str, Any]:
    """Fix common issues in output"""
    fixed = output.copy()
    
    if "summary" not in fixed:
        fixed["summary"] = {"executive": "Technical summary", "technical_deep_dive": ["Technical content present"]}
    
    if "quiz" not in fixed:
        fixed["quiz"] = []
    
    if "metadata" not in fixed:
        fixed["metadata"] = {"page_count": 0, "technical_density": "medium"}
    
    while len(fixed.get("quiz", [])) < 5:
        fixed["quiz"].append({"type": "mcq", "question": "Sample question?", "options": ["A) Yes", "B) No"], "correct_answer": "A", "explanation": "Sample explanation"})
    
    return fixed
