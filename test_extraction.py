#!/usr/bin/env python3
"""Test W9 extraction directly from text."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.extractors.w9_extractor import W9Extractor
from src.config import settings

def test_extraction():
    """Test W9 extraction from sample text."""
    
    # Sample W9 text content
    sample_text = """
    Name (as shown on your income tax return): John Smith
    Business name/disregarded entity name, if different from above: Smith Consulting LLC
    LLC - Single Member
    Address (number, street, and apt. or suite no.): 123 Main Street, Suite 100
    City, state, and ZIP code: Indianapolis, IN 46204
    SSN or EIN: 123-45-6789
    """
    
    try:
        # Initialize extractor
        extractor = W9Extractor()
        
        # Extract from text
        result = extractor._extract_from_text(sample_text)
        
        print("=== W9 Extraction Results ===")
        print(f"Name: {result.name}")
        print(f"Business Name: {result.business_name}")
        print(f"Business Type: {result.business_type}")
        print(f"Address: {result.address_line1}")
        print(f"City: {result.city}")
        print(f"State: {result.state}")
        print(f"ZIP Code: {result.zip_code}")
        print(f"TIN: {result.tin}")
        print(f"Confidence: {result.confidence:.2%}")
        
        return result
        
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    test_extraction()
