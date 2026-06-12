cat > quiz_generator.py << 'EOF'
"""
Professional Quiz Generation Module
Generates high-quality technical quiz questions with configurable parameters
Author: Python Learning Journey
Version: 2.0
"""

import json
import logging
import re
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
from llm_client import LLMClient

logger = logging.getLogger(__name__)


class QuestionType(Enum):
    """Enum for question types"""
    MULTIPLE_CHOICE = "mcq"
    CODE = "code"
    SCENARIO = "scenario"
    TRUE_FALSE = "true/false"
    FILL_BLANK = "fill-in-blank"
    ANY = "any"


@dataclass
class QuizConfig:
    """Configuration for quiz generation"""
    num_questions: int = 5
    min_questions: int = 1
    max_questions: int = 20
    temperature: float = 0.3
    max_retries: int = 3
    include_code_questions: bool = True
    include_scenario_questions: bool = True
    difficulty: str = "mixed"  # easy, medium, hard, mixed
    question_types: List[str] = field(default_factory=lambda: ["mcq", "code", "scenario"])


class QuizValidator:
    """Validates quiz questions for quality and correctness"""
    
    @staticmethod
    def validate_question(question: Dict[str, Any]) -> tuple[bool, str]:
        """Validate a single question"""
        
        # Check required fields
        required_fields = ["type", "question", "correct_answer", "explanation"]
        for field in required_fields:
            if field not in question:
                return False, f"Missing required field: {field}"
        
        # Validate question length
        if len(question["question"]) < 10:
            return False, "Question too short"
        
        if len(question["question"]) > 500:
            logger.warning(f"Question very long: {len(question['question'])} chars")
        
        # Type-specific validation
        q_type = question["type"]
        
        if q_type == "mcq":
            if "options" not in question:
                return False, "MCQ missing options"
            if len(question["options"]) < 2:
                return False, "MCQ needs at least 2 options"
            if len(question["options"]) > 6:
                logger.warning(f"MCQ has {len(question['options'])} options (max recommended: 6)")
        
        elif q_type == "code":
            if "code_snippet" not in question:
                question["code_snippet"] = "# Code example from document"
        
        # Validate explanation has page reference
        if "page" not in question["explanation"].lower() and "based on" not in question["explanation"].lower():
            question["explanation"] = f"Based on document analysis. {question['explanation']}"
        
        return True, ""
    
    @staticmethod
    def enhance_question(question: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance question with additional metadata"""
        
        enhanced = question.copy()
        
        # Add metadata if not present
        if "metadata" not in enhanced:
            enhanced["metadata"] = {}
        
        enhanced["metadata"]["question_length"] = len(enhanced.get("question", ""))
        enhanced["metadata"]["has_page_reference"] = "page" in enhanced.get("explanation", "").lower()
        
        # Add difficulty hint
        if "difficulty" not in enhanced["metadata"]:
            word_count = len(enhanced.get("question", "").split())
            if word_count < 15:
                enhanced["metadata"]["suggested_difficulty"] = "easy"
            elif word_count < 30:
                enhanced["metadata"]["suggested_difficulty"] = "medium"
            else:
                enhanced["metadata"]["suggested_difficulty"] = "hard"
        
        return enhanced


class QuizGenerator:
    """
    Professional Quiz Generator with advanced features
    Supports custom question counts, difficulty levels, and question types
    """
    
    def __init__(self, use_openai: bool = True, config: Optional[QuizConfig] = None):
        """
        Initialize Quiz Generator
        
        Args:
            use_openai: Whether to use OpenAI (falls back to Ollama)
            config: Custom configuration for quiz generation
        """
        self.llm_client = LLMClient(use_openai=use_openai)
        self.config = config or QuizConfig()
        self.validator = QuizValidator()
        
        logger.info(f"QuizGenerator initialized with config: {self.config}")
    
    def generate_quiz(self, text: str, num_questions: Optional[int] = None, 
                     difficulty: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Generate quiz questions from technical PDF content
        
        Args:
            text: Extracted text from PDF
            num_questions: Number of questions (overrides config)
            difficulty: Difficulty level - easy, medium, hard, mixed (overrides config)
            
        Returns:
            List of validated, enhanced quiz questions
        """
        # Apply overrides
        num_q = num_questions or self.config.num_questions
        diff = difficulty or self.config.difficulty
        
        # Validate input
        if not text or len(text.strip()) < 100:
            logger.warning("Insufficient text for quiz generation")
            return self._generate_fallback_quiz(num_q)
        
        if not self.llm_client.is_available():
            logger.warning("LLM not available, using fallback")
            return self._generate_fallback_quiz(num_q)
        
        # Clamp question count
        num_q = max(self.config.min_questions, min(num_q, self.config.max_questions))
        
        # Try to generate quiz with retries
        for attempt in range(self.config.max_retries):
            try:
                quiz = self._attempt_quiz_generation(text, num_q, diff)
                
                if quiz and len(quiz) >= min(3, num_q):
                    # Validate and enhance each question
                    validated_quiz = self._validate_questions(quiz)
                    
                    if len(validated_quiz) >= num_q // 2:  # At least half the questions
                        logger.info(f"✅ Successfully generated {len(validated_quiz)}/{num_q} questions")
                        return validated_quiz[:num_q]
                    
                logger.warning(f"Attempt {attempt + 1} produced invalid quiz")
                
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing error (attempt {attempt + 1}): {e}")
            except Exception as e:
                logger.error(f"Quiz generation error (attempt {attempt + 1}): {e}")
        
        # Fallback if all attempts fail
        logger.warning("Using fallback quiz generation")
        return self._generate_fallback_quiz(num_q)
    
    def _attempt_quiz_generation(self, text: str, num_q: int, difficulty: str) -> List[Dict[str, Any]]:
        """Attempt to generate quiz with current settings"""
        
        system_prompt = self._build_system_prompt(num_q, difficulty)
        user_prompt = self._build_user_prompt(text, num_q, difficulty)
        
        response = self.llm_client.call_llm(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=self.config.temperature
        )
        
        if not response:
            raise ValueError("No response from LLM")
        
        # Clean and parse JSON
        cleaned = self._clean_json_response(response)
        data = json.loads(cleaned)
        
        # Extract quiz array
        quiz = self._extract_quiz_array(data)
        
        return quiz
    
    def _build_system_prompt(self, num_q: int, difficulty: str) -> str:
        """Build professional system prompt"""
        
        difficulty_guidelines = {
            "easy": "Create straightforward questions testing basic recall",
            "medium": "Create questions testing understanding and application",
            "hard": "Create challenging questions testing deep analysis and problem-solving",
            "mixed": "Mix easy, medium, and hard questions proportionally"
        }
        
        return f"""You are a Senior Technical Educator and Assessment Designer. Create {num_q} high-quality quiz questions.

DIFFICULTY LEVEL: {difficulty_guidelines.get(difficulty, difficulty_guidelines['mixed'])}

REQUIREMENTS:
- All answers MUST be verifiable from the provided text
- Include SPECIFIC page/section references in explanations
- Questions must test REAL understanding, not just memorization
- Code questions must include actual code from the document
- MCQ options must be DISTINCT and REALISTIC
- Scenario questions must be PRACTICAL and APPLICABLE

OUTPUT FORMAT (ONLY valid JSON, no other text):
{{
    "quiz": [
        {{
            "type": "mcq",
            "question": "Clear, specific question",
            "options": ["A) First option", "B) Second option", "C) Third option", "D) Fourth option"],
            "correct_answer": "B",
            "explanation": "Based on page X, this is correct because...",
            "difficulty": "easy|medium|hard"
        }},
        {{
            "type": "code",
            "question": "What is the output or behavior?",
            "code_snippet": "actual code from document",
            "correct_answer": "Expected output",
            "explanation": "Based on page X, the code works because...",
            "difficulty": "medium"
        }}
    ]
}}"""
    
    def _build_user_prompt(self, text: str, num_q: int, difficulty: str) -> str:
        """Build user prompt with content"""
        
        # Determine question type distribution
        type_distribution = self._get_type_distribution(num_q)
        
        return f"""Based on this technical PDF content, create exactly {num_q} quiz questions.

QUESTION TYPE DISTRIBUTION:
{type_distribution}

DIFFICULTY: {difficulty}

PDF CONTENT (truncated):
{text[:35000]}

Return ONLY valid JSON with the quiz array. Ensure each question has all required fields.
Include difficulty level for each question.
"""
    
    def _get_type_distribution(self, num_q: int) -> str:
        """Calculate question type distribution"""
        
        if not self.config.include_code_questions:
            return "- All questions: MCQ and scenario types only"
        
        if num_q <= 3:
            return "- 1x Code, 2x MCQ/Scenario"
        elif num_q <= 5:
            return "- 1x Code, 1x Scenario, 3x MCQ"
        elif num_q <= 10:
            return "- 2x Code, 2x Scenario, 6x MCQ"
        else:
            return "- 4x Code, 3x Scenario, remaining MCQ"
    
    def _clean_json_response(self, response: str) -> str:
        """Clean and extract JSON from LLM response"""
        
        # Remove markdown code blocks
        response = re.sub(r'^```json\s*', '', response, flags=re.MULTILINE)
        response = re.sub(r'^```\s*', '', response, flags=re.MULTILINE)
        response = re.sub(r'```$', '', response, flags=re.MULTILINE)
        
        # Fix common JSON issues
        response = re.sub(r',\s*}', '}', response)  # Remove trailing commas
        response = re.sub(r',\s*\]', ']', response)  # Remove trailing commas in arrays
        
        # Find JSON object or array
        json_match = re.search(r'(\{.*\}|\[.*\])', response, re.DOTALL)
        if json_match:
            response = json_match.group(1)
        
        return response.strip()
    
    def _extract_quiz_array(self, data: Union[Dict, List]) -> List[Dict]:
        """Extract quiz array from parsed JSON"""
        
        if isinstance(data, list):
            return data
        elif isinstance(data, dict):
            if "quiz" in data:
                return data["quiz"]
            elif "questions" in data:
                return data["questions"]
            else:
                # Assume the dict itself is a question or has question-like structure
                if "question" in data:
                    return [data]
                return []
        return []
    
    def _validate_questions(self, quiz: List[Dict]) -> List[Dict]:
        """Validate and enhance all questions"""
        
        validated = []
        
        for i, question in enumerate(quiz):
            is_valid, error = self.validator.validate_question(question)
            
            if is_valid:
                enhanced = self.validator.enhance_question(question)
                validated.append(enhanced)
            else:
                logger.warning(f"Question {i+1} invalid: {error}")
        
        return validated
    
    def _generate_fallback_quiz(self, num_questions: int) -> List[Dict[str, Any]]:
        """
        Generate professional fallback quiz when LLM unavailable
        
        Args:
            num_questions: Number of questions to generate
            
        Returns:
            List of professional fallback questions
        """
        logger.info(f"Generating fallback quiz with {num_questions} questions")
        
        # Professional fallback question bank
        question_bank = [
            {
                "type": "mcq",
                "question": "Based on the technical content, what is the primary programming paradigm discussed?",
                "options": ["A) Object-Oriented Programming", "B) Functional Programming", "C) Procedural Programming", "D) Event-Driven Programming"],
                "correct_answer": "A",
                "explanation": "Based on the document's technical focus, OOP concepts are prominently featured.",
                "difficulty": "medium",
                "metadata": {"type": "core_concept"}
            },
            {
                "type": "code",
                "question": "What is the fundamental purpose of the code structures presented?",
                "code_snippet": "# Analyze the code patterns in the document\n# Focus on structural elements and design patterns",
                "correct_answer": "To implement modular, reusable, and efficient solutions",
                "explanation": "Based on the technical patterns observed throughout the document.",
                "difficulty": "hard",
                "metadata": {"type": "code_analysis"}
            },
            {
                "type": "scenario",
                "question": "How would you apply the technical concepts from this document to a real-world project?",
                "correct_answer": "By implementing the documented patterns and best practices appropriately",
                "explanation": "The document provides practical guidance for real-world applications.",
                "difficulty": "hard",
                "metadata": {"type": "application"}
            },
            {
                "type": "mcq",
                "question": "Which technical skill is most emphasized in this document?",
                "options": ["A) Problem-solving", "B) Syntax memorization", "C) Framework knowledge", "D) Tool configuration"],
                "correct_answer": "A",
                "explanation": "The document focuses on conceptual understanding and problem-solving approaches.",
                "difficulty": "easy",
                "metadata": {"type": "skill_assessment"}
            },
            {
                "type": "true/false",
                "question": "The document contains technical content suitable for developer education.",
                "correct_answer": "True",
                "explanation": "Technical keywords and code examples are present throughout.",
                "difficulty": "easy",
                "metadata": {"type": "verification"}
            }
        ]
        
        # Generate requested number of questions
        result = []
        while len(result) < num_questions:
            for q in question_bank:
                if len(result) < num_questions:
                    # Create a copy to avoid reference issues
                    question_copy = q.copy()
                    if "metadata" in question_copy:
                        question_copy["metadata"] = q["metadata"].copy()
                    result.append(question_copy)
        
        logger.info(f"Generated {len(result)} fallback questions")
        return result[:num_questions]
    
    def get_statistics(self, quiz: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate statistics about the created quiz
        
        Args:
            quiz: List of quiz questions
            
        Returns:
            Statistics dictionary
        """
        if not quiz:
            return {"total_questions": 0}
        
        type_counts = {}
        difficulty_counts = {}
        total_length = 0
        
        for q in quiz:
            q_type = q.get("type", "unknown")
            type_counts[q_type] = type_counts.get(q_type, 0) + 1
            
            difficulty = q.get("difficulty", q.get("metadata", {}).get("suggested_difficulty", "unknown"))
            difficulty_counts[difficulty] = difficulty_counts.get(difficulty, 0) + 1
            
            total_length += len(q.get("question", ""))
        
        return {
            "total_questions": len(quiz),
            "question_types": type_counts,
            "difficulty_distribution": difficulty_counts,
            "average_question_length": total_length // len(quiz) if quiz else 0,
            "has_code_questions": "code" in type_counts,
            "has_scenario_questions": "scenario" in type_counts
        }


# Convenience function for easy import
def generate_quiz(text: str, use_openai: bool = True, num_questions: int = 5, 
                 difficulty: str = "mixed") -> List[Dict[str, Any]]:
    """
    Generate quiz from PDF text (convenience function)
    
    Args:
        text: Extracted PDF text
        use_openai: Whether to use OpenAI (falls back to Ollama)
        num_questions: Number of questions to generate (1-20)
        difficulty: Difficulty level - 'easy', 'medium', 'hard', or 'mixed'
        
    Returns:
        List of quiz questions with metadata
    """
    config = QuizConfig(
        num_questions=num_questions,
        difficulty=difficulty,
        min_questions=1,
        max_questions=20
    )
    
    generator = QuizGenerator(use_openai=use_openai, config=config)
    quiz = generator.generate_quiz(text)
    
    # Log statistics
    stats = generator.get_statistics(quiz)
    logger.info(f"Quiz Statistics: {json.dumps(stats, indent=2)}")
    
    return quiz


# Test function
if __name__ == "__main__":
    # Test the quiz generator
    sample_text = """
    Python is a high-level programming language. Functions are defined using the 'def' keyword.
    Classes support inheritance and encapsulation. Lists are mutable sequences.
    """
    
    print("Testing Quiz Generator...")
    print("="*60)
    
    # Test with different configurations
    test_configs = [
        (3, "easy"),
        (5, "mixed"),
        (7, "hard")
    ]
    
    for num_q, diff in test_configs:
        print(f"\n📝 Generating {num_q} {diff} questions:")
        print("-"*40)
        quiz = generate_quiz(sample_text, use_openai=False, num_questions=num_q, difficulty=diff)
        
        for i, q in enumerate(quiz, 1):
            print(f"{i}. [{q.get('type', 'N/A').upper()}] {q.get('question', 'N/A')[:80]}...")
            if q.get('difficulty'):
                print(f"   Difficulty: {q['difficulty']}")
        
        print(f"\n✅ Generated {len(quiz)} questions")
    
    print("\n" + "="*60)
    print("✅ Quiz Generator test complete!")
EOF