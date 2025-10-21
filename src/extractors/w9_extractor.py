"""W9 form extraction using OpenAI API."""

import base64
import hashlib
import json
from pathlib import Path
from typing import Optional, Union

from openai import OpenAI
from PIL import Image
import PyPDF2

from src.config import settings
from src.logger import logger
from src.models import W9ExtractionResult, BusinessTypeEnum


class W9Extractor:
    """Extracts structured data from W9 forms using OpenAI's GPT-4 Vision."""

    EXTRACTION_PROMPT = """
You are an expert at extracting information from IRS W-9 tax forms.
Please extract the following information from this W-9 form and return it as a JSON object:

{
  "name": "Individual or entity name from line 1",
  "business_name": "Business name/disregarded entity name from line 2 (if different)",
  "business_type": "One of: Individual/Sole Proprietor, C Corporation, S Corporation, Partnership, Trust/Estate, LLC - C Corporation, LLC - S Corporation, LLC - Partnership, LLC - Single Member, Other, Unknown",
  "address_line1": "Street address or P.O. box",
  "address_line2": "Apartment or suite number (if applicable)",
  "city": "City name",
  "state": "Two-letter state code (e.g., IN, CA, NY)",
  "zip_code": "ZIP code",
  "tin": "Taxpayer Identification Number (SSN or EIN)",
  "exempt_payee_code": "Exempt payee code (if any)",
  "exemption_code": "Exemption from FATCA reporting code (if any)",
  "confidence": 0.95,
  "extraction_notes": "Any notes about extraction quality or issues"
}

IMPORTANT:
1. For business_type, check the boxes in section 3 of the form and map to the exact strings listed above
2. For state, return ONLY the two-letter code (e.g., "IN" not "Indiana")
3. Set confidence between 0.0 and 1.0 based on image quality and clarity
4. If information is unclear or missing, use null for that field
5. Return ONLY valid JSON, no additional text

Extract the information now:
"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the W9 extractor.
        
        Args:
            api_key: OpenAI API key. If None, uses settings.
        """
        self.api_key = api_key or settings.openai_api_key
        self.client = OpenAI(api_key=self.api_key)
        logger.info("W9Extractor initialized")

    def _compute_file_hash(self, file_path: Path) -> str:
        """
        Compute SHA-256 hash of a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Hexadecimal hash string
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _convert_pdf_to_image(self, pdf_path: Path) -> Optional[Path]:
        """
        Convert first page of PDF to image.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Path to generated image or None if conversion fails
        """
        try:
            # For production, use pdf2image library with poppler
            # For simplicity here, we'll just return None and handle PDFs differently
            logger.warning(f"PDF to image conversion not implemented for {pdf_path}")
            return None
        except Exception as e:
            logger.error(f"Error converting PDF to image: {e}", exc_info=True)
            return None

    def _encode_image(self, image_path: Path) -> str:
        """
        Encode image to base64 string.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Base64 encoded string
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")

    def _extract_from_image(self, image_path: Path) -> W9ExtractionResult:
        """
        Extract W9 data from an image using GPT-4 Vision.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Extracted W9 data
        """
        try:
            # Encode image
            base64_image = self._encode_image(image_path)
            
            # Call OpenAI API
            logger.info(f"Calling OpenAI API for image: {image_path}")
            response = self.client.chat.completions.create(
                model="gpt-4-vision-preview",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": self.EXTRACTION_PROMPT
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=1000,
                temperature=0.1,
            )
            
            # Parse response
            content = response.choices[0].message.content
            logger.debug(f"OpenAI response: {content}")
            
            # Extract JSON from response
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
            else:
                raise ValueError("No JSON found in response")
            
            # Normalize business type
            if data.get("business_type"):
                data["business_type"] = self._normalize_business_type(data["business_type"])
            
            # Create result object
            result = W9ExtractionResult(**data)
            logger.info(f"Successfully extracted W9 data from {image_path}")
            return result
            
        except Exception as e:
            logger.error(f"Error extracting from image {image_path}: {e}", exc_info=True)
            # Return minimal result with low confidence
            return W9ExtractionResult(
                name="Unknown",
                business_type=BusinessTypeEnum.UNKNOWN.value,
                confidence=0.0,
                extraction_notes=f"Extraction failed: {str(e)}"
            )

    def _extract_from_pdf(self, pdf_path: Path) -> W9ExtractionResult:
        """
        Extract W9 data from a PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted W9 data
        """
        try:
            # Try to extract text from PDF first
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text()
            
            if text.strip():
                # Use GPT-4 to extract from text
                logger.info(f"Extracting from PDF text: {pdf_path}")
                return self._extract_from_text(text)
            else:
                # Convert to image and extract
                logger.info(f"PDF has no text, converting to image: {pdf_path}")
                image_path = self._convert_pdf_to_image(pdf_path)
                if image_path:
                    return self._extract_from_image(image_path)
                else:
                    raise ValueError("Could not extract text or convert PDF to image")
                    
        except Exception as e:
            logger.error(f"Error extracting from PDF {pdf_path}: {e}", exc_info=True)
            return W9ExtractionResult(
                name="Unknown",
                business_type=BusinessTypeEnum.UNKNOWN.value,
                confidence=0.0,
                extraction_notes=f"PDF extraction failed: {str(e)}"
            )

    def _extract_from_text(self, text: str) -> W9ExtractionResult:
        """
        Extract W9 data from text using GPT-4.
        
        Args:
            text: Text content from W9 form
            
        Returns:
            Extracted W9 data
        """
        try:
            logger.info("Calling OpenAI API for text extraction")
            response = self.client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {
                        "role": "user",
                        "content": f"{self.EXTRACTION_PROMPT}\n\nW9 Form Text:\n{text}"
                    }
                ],
                response_format={"type": "json_object"},
                max_tokens=1000,
                temperature=0.1,
            )
            
            content = response.choices[0].message.content
            logger.debug(f"OpenAI response: {content}")
            data = json.loads(content)
            
            # Normalize business type
            if data.get("business_type"):
                data["business_type"] = self._normalize_business_type(data["business_type"])
            
            result = W9ExtractionResult(**data)
            logger.info("Successfully extracted W9 data from text")
            return result
            
        except Exception as e:
            logger.error(f"Error extracting from text: {e}", exc_info=True)
            return W9ExtractionResult(
                name="Unknown",
                business_type=BusinessTypeEnum.UNKNOWN.value,
                confidence=0.0,
                extraction_notes=f"Text extraction failed: {str(e)}"
            )

    def _normalize_business_type(self, business_type: str) -> str:
        """
        Normalize business type to standard enum value.
        
        Args:
            business_type: Raw business type string
            
        Returns:
            Normalized business type
        """
        business_type_lower = business_type.lower().strip()
        
        # Map common variations
        type_mapping = {
            "individual": BusinessTypeEnum.INDIVIDUAL.value,
            "sole proprietor": BusinessTypeEnum.INDIVIDUAL.value,
            "c corp": BusinessTypeEnum.C_CORPORATION.value,
            "c corporation": BusinessTypeEnum.C_CORPORATION.value,
            "s corp": BusinessTypeEnum.S_CORPORATION.value,
            "s corporation": BusinessTypeEnum.S_CORPORATION.value,
            "partnership": BusinessTypeEnum.PARTNERSHIP.value,
            "trust": BusinessTypeEnum.TRUST_ESTATE.value,
            "estate": BusinessTypeEnum.TRUST_ESTATE.value,
        }
        
        for key, value in type_mapping.items():
            if key in business_type_lower:
                return value
        
        # Check for LLC variations
        if "llc" in business_type_lower:
            if "c corp" in business_type_lower or "c-corp" in business_type_lower:
                return BusinessTypeEnum.LLC_C.value
            elif "s corp" in business_type_lower or "s-corp" in business_type_lower:
                return BusinessTypeEnum.LLC_S.value
            elif "partnership" in business_type_lower:
                return BusinessTypeEnum.LLC_P.value
            elif "single" in business_type_lower:
                return BusinessTypeEnum.LLC_SINGLE.value
            else:
                return BusinessTypeEnum.LLC_SINGLE.value  # Default LLC type
        
        # Check if it matches any enum value exactly
        for enum_type in BusinessTypeEnum:
            if enum_type.value.lower() == business_type_lower:
                return enum_type.value
        
        return BusinessTypeEnum.OTHER.value

    def extract_from_file(
        self,
        file_path: Union[str, Path]
    ) -> tuple[W9ExtractionResult, str]:
        """
        Extract W9 data from a file (PDF or image).
        
        Args:
            file_path: Path to W9 form file
            
        Returns:
            Tuple of (extraction result, file hash)
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")
        
        logger.info(f"Processing W9 form: {file_path}")
        
        # Compute file hash
        file_hash = self._compute_file_hash(file_path)
        
        # Extract based on file type
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            result = self._extract_from_pdf(file_path)
        elif suffix in [".jpg", ".jpeg", ".png", ".gif", ".bmp"]:
            result = self._extract_from_image(file_path)
        else:
            logger.error(f"Unsupported file type: {suffix}")
            raise ValueError(f"Unsupported file type: {suffix}")
        
        return result, file_hash

