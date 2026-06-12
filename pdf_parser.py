"""
PDF Text Extraction Module
Handles PDF parsing with special attention to code blocks and tables
"""

import pdfplumber
import logging
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text from PDF while preserving code blocks and table structures
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Extracted text as a single string with preserved formatting
    """
    full_text = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                logger.debug(f"Processing page {page_num}/{len(pdf.pages)}")
                
                # Extract text with better layout preservation
                page_text = extract_page_content(page)
                
                if page_text and page_text.strip():
                    full_text.append(f"\n--- Page {page_num} ---\n")
                    full_text.append(page_text)
                
                # Extract tables if present
                tables = extract_tables(page, page_num)
                if tables:
                    full_text.append(tables)
    
    except Exception as e:
        logger.error(f"Failed to parse PDF: {str(e)}")
        raise Exception(f"PDF parsing failed: {str(e)}")
    
    return '\n'.join(full_text)


def extract_page_content(page) -> str:
    """
    Extract content from a single page with special handling for code blocks
    
    Args:
        page: pdfplumber page object
        
    Returns:
        Extracted text from the page
    """
    # Get regular text
    text = page.extract_text()
    
    if not text:
        return ""
    
    # Try to preserve code blocks (lines with indentation or monospace)
    lines = text.split('\n')
    processed_lines = []
    
    for line in lines:
        # Detect potential code lines (indented or containing common code patterns)
        if (line.startswith('    ') or line.startswith('\t') or
            any(pattern in line for pattern in ['def ', 'class ', 'import ', 'from ', 'return ',
                                                  'if ', 'for ', 'while ', 'print(', 'function('])):
            processed_lines.append(f"CODE: {line}")
        else:
            processed_lines.append(line)
    
    return '\n'.join(processed_lines)


def extract_tables(page, page_num: int) -> str:
    """
    Extract tables from a page and format them as text
    
    Args:
        page: pdfplumber page object
        page_num: Page number for reference
        
    Returns:
        Formatted table text
    """
    tables = page.extract_tables()
    
    if not tables:
        return ""
    
    formatted_tables = [f"\n--- Table on Page {page_num} ---"]
    
    for table in tables:
        if table and len(table) > 0:
            # Convert table to a readable format
            for row in table:
                if any(cell for cell in row if cell and cell.strip()):
                    formatted_row = " | ".join([str(cell).strip() if cell else "" for cell in row])
                    formatted_tables.append(formatted_row)
            formatted_tables.append("")  # Add empty line between tables
    
    return '\n'.join(formatted_tables)


def get_page_count(pdf_path: str) -> int:
    """
    Get the number of pages in the PDF
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Number of pages
    """
    try:
        with pdfplumber.open(pdf_path) as pdf:
            return len(pdf.pages)
    except Exception as e:
        logger.error(f"Failed to get page count: {str(e)}")
        return 0


def extract_code_blocks(pdf_path: str) -> List[Dict[str, Any]]:
    """
    Specifically extract code blocks from the PDF
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        List of dictionaries containing code blocks with metadata
    """
    code_blocks = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                
                if not text:
                    continue
                
                # Look for common code block indicators
                lines = text.split('\n')
                in_code_block = False
                current_block = []
                
                for line in lines:
                    # Detect start of code block
                    if line.strip().startswith('```') or line.strip().startswith('~~~'):
                        if in_code_block:
                            # End of code block
                            if current_block:
                                code_blocks.append({
                                    'page': page_num,
                                    'code': '\n'.join(current_block)
                                })
                                current_block = []
                            in_code_block = False
                        else:
                            in_code_block = True
                        continue
                    
                    # Detect code by indentation or common patterns
                    if not in_code_block and (line.startswith('    ') or line.startswith('\t')):
                        in_code_block = True
                        current_block.append(line)
                    elif in_code_block:
                        if line.strip() and (line.startswith('    ') or line.startswith('\t') or
                                           any(keyword in line for keyword in ['def ', 'class ', 'import '])):
                            current_block.append(line)
                        else:
                            # End of code block
                            if current_block:
                                code_blocks.append({
                                    'page': page_num,
                                    'code': '\n'.join(current_block)
                                })
                                current_block = []
                            in_code_block = False
    
    except Exception as e:
        logger.error(f"Error extracting code blocks: {str(e)}")
    
    return code_blocks