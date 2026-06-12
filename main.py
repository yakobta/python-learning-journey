"""
PDF Technical Summarizer & Quiz Generator
Main orchestration file for the AI-powered PDF analysis tool
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any
import os

from pdf_parser import extract_pdf_text, get_page_count
from summarizer import generate_summary
from quiz_generator import generate_quiz
from validator import validate_output

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pdf_analyzer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def setup_environment() -> None:
    """Check and set up environment variables"""
    # Check for OpenAI key (optional)
    if os.getenv("OPENAI_API_KEY"):
        logger.info("OpenAI API key found. Using OpenAI as primary LLM.")
    else:
        logger.info("No OpenAI API key found. Will attempt to use Ollama locally.")
        logger.info("To use Ollama, run: ollama pull llama3")


def load_pdf(pdf_path: str) -> tuple[str, int]:
    """
    Load and extract text from PDF file
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Tuple of (extracted_text, page_count)
        
    Raises:
        FileNotFoundError: If PDF doesn't exist
        ValueError: If PDF has no extractable text
    """
    logger.info(f"Loading PDF: {pdf_path}")
    
    # Check if file exists
    if not Path(pdf_path).exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    # Extract text
    text = extract_pdf_text(pdf_path)
    
    if not text or len(text.strip()) < 100:
        raise ValueError("PDF has insufficient text content or could not be parsed")
    
    # Get page count
    page_count = get_page_count(pdf_path)
    
    logger.info(f"Successfully extracted {len(text)} characters from {page_count} pages")
    
    # Truncate if too long (save tokens)
    if len(text) > 50000:
        logger.warning(f"Text too long ({len(text)} chars). Truncating to 50000 characters.")
        text = text[:50000]
    
    return text, page_count


def detect_technical_content(text: str) -> bool:
    """
    Quick heuristic to detect if PDF contains technical content
    
    Args:
        text: Extracted text from PDF
        
    Returns:
        True if technical content detected, False otherwise
    """
    technical_keywords = [
        'python', 'java', 'javascript', 'code', 'function', 'class',
        'algorithm', 'api', 'endpoint', 'database', 'sql', 'nosql',
        'architecture', 'microservice', 'docker', 'kubernetes', 'aws',
        'azure', 'cloud', 'framework', 'library', 'package', 'import',
        'def ', 'return', 'var ', 'const ', 'let '
    ]
    
    text_lower = text.lower()
    keyword_count = sum(1 for keyword in technical_keywords if keyword in text_lower)
    
    # If at least 3 technical keywords found, consider it technical
    is_technical = keyword_count >= 3
    
    if not is_technical:
        logger.warning(f"Only {keyword_count} technical keywords found. PDF may not be technical.")
    
    return is_technical


def main(pdf_path: str, output_path: str = "output.json") -> Dict[str, Any]:
    """
    Main execution function
    
    Args:
        pdf_path: Path to the PDF file
        output_path: Path to save the output JSON
        
    Returns:
        Dictionary containing summary, quiz, and metadata
    """
    try:
        # Setup
        setup_environment()
        
        # Load and extract PDF
        text, page_count = load_pdf(pdf_path)
        
        # Check if content is technical
        if not detect_technical_content(text):
            return {"error": "Non-technical PDF - No technical content detected"}
        
        # Generate summary
        logger.info("Generating technical summary...")
        summary = generate_summary(text)
        
        # Generate quiz
        logger.info("Generating quiz questions...")
        quiz = generate_quiz(text)
        
        # Create final output
        output = {
            "summary": summary,
            "quiz": quiz,
            "metadata": {
                "page_count": page_count,
                "technical_density": calculate_technical_density(text)
            }
        }
        
        # Validate output structure
        is_valid, error_msg = validate_output(output)
        if not is_valid:
            logger.error(f"Output validation failed: {error_msg}")
            return {"error": f"Generated output is invalid: {error_msg}"}
        
        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Success! Output saved to {output_path}")
        
        # Also print summary to console
        print("\n" + "="*60)
        print("EXECUTIVE SUMMARY")
        print("="*60)
        print(summary.get("executive", "No summary generated"))
        print("\n" + "="*60)
        print(f"✅ Generated {len(quiz)} quiz questions")
        print(f"✅ Output saved to: {output_path}")
        print("="*60 + "\n")
        
        return output
        
    except FileNotFoundError as e:
        logger.error(str(e))
        return {"error": str(e)}
    except ValueError as e:
        logger.error(str(e))
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return {"error": f"Processing failed: {str(e)}"}


def calculate_technical_density(text: str) -> str:
    """Calculate technical density of the content"""
    technical_terms = [
        'code', 'function', 'class', 'algorithm', 'api', 'database',
        'server', 'client', 'request', 'response', 'variable', 'loop',
        'conditional', 'array', 'object', 'method', 'property'
    ]
    
    words = text.lower().split()
    total_words = len(words)
    
    if total_words == 0:
        return "low"
    
    tech_term_count = sum(1 for word in words if word in technical_terms)
    density = tech_term_count / total_words
    
    if density > 0.05:
        return "high"
    elif density > 0.02:
        return "medium"
    else:
        return "low"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Analyze technical PDFs: generate summaries and quizzes for developers"
    )
    parser.add_argument(
        "pdf_path",
        type=str,
        help="Path to the PDF file to analyze"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="output.json",
        help="Output JSON file path (default: output.json)"
    )
    
    args = parser.parse_args()
    
    result = main(args.pdf_path, args.output)
    
    if "error" in result:
        print(f"\n❌ Error: {result['error']}")
        sys.exit(1)
    else:
        sys.exit(0)