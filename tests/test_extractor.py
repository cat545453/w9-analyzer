"""Unit tests for W9 extractor."""

import pytest
import hashlib
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.extractors.w9_extractor import W9Extractor
from src.models import W9ExtractionResult, BusinessTypeEnum


class TestW9Extractor:
    """Tests for W9Extractor class."""

    def test_extractor_initialization(self):
        """Test W9Extractor initialization."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor(api_key="test_key")
            assert extractor.api_key == "test_key"

    def test_compute_file_hash(self, tmp_path):
        """Test file hash computation."""
        # Create a temporary file
        test_file = tmp_path / "test.txt"
        test_content = b"test content"
        test_file.write_bytes(test_content)
        
        # Compute expected hash
        expected_hash = hashlib.sha256(test_content).hexdigest()
        
        # Test hash computation
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            computed_hash = extractor._compute_file_hash(test_file)
        
        assert computed_hash == expected_hash

    def test_normalize_business_type_individual(self):
        """Test normalizing individual/sole proprietor business type."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            
            assert extractor._normalize_business_type("Individual") == BusinessTypeEnum.INDIVIDUAL.value
            assert extractor._normalize_business_type("Sole Proprietor") == BusinessTypeEnum.INDIVIDUAL.value
            assert extractor._normalize_business_type("individual/sole proprietor") == BusinessTypeEnum.INDIVIDUAL.value

    def test_normalize_business_type_corporation(self):
        """Test normalizing corporation business types."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            
            assert extractor._normalize_business_type("C Corporation") == BusinessTypeEnum.C_CORPORATION.value
            assert extractor._normalize_business_type("C Corp") == BusinessTypeEnum.C_CORPORATION.value
            assert extractor._normalize_business_type("S Corporation") == BusinessTypeEnum.S_CORPORATION.value
            assert extractor._normalize_business_type("S Corp") == BusinessTypeEnum.S_CORPORATION.value

    def test_normalize_business_type_llc(self):
        """Test normalizing LLC business types."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            
            assert extractor._normalize_business_type("LLC - C Corporation") == BusinessTypeEnum.LLC_C.value
            assert extractor._normalize_business_type("LLC - S Corporation") == BusinessTypeEnum.LLC_S.value
            assert extractor._normalize_business_type("LLC - Partnership") == BusinessTypeEnum.LLC_P.value
            assert extractor._normalize_business_type("LLC - Single Member") == BusinessTypeEnum.LLC_SINGLE.value
            assert extractor._normalize_business_type("LLC") == BusinessTypeEnum.LLC_SINGLE.value

    def test_normalize_business_type_other(self):
        """Test normalizing other business types."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            
            assert extractor._normalize_business_type("Partnership") == BusinessTypeEnum.PARTNERSHIP.value
            assert extractor._normalize_business_type("Trust") == BusinessTypeEnum.TRUST_ESTATE.value
            assert extractor._normalize_business_type("Estate") == BusinessTypeEnum.TRUST_ESTATE.value

    def test_normalize_business_type_unknown(self):
        """Test normalizing unknown business type."""
        with patch('src.extractors.w9_extractor.OpenAI'):
            extractor = W9Extractor()
            
            result = extractor._normalize_business_type("Some Random Type")
            assert result == BusinessTypeEnum.OTHER.value

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_extract_from_text_success(self, mock_openai):
        """Test successful extraction from text."""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = '''{
            "name": "John Doe",
            "business_name": "Doe Enterprises",
            "business_type": "LLC - Single Member",
            "address_line1": "123 Main St",
            "city": "Indianapolis",
            "state": "IN",
            "zip_code": "46204",
            "tin": "12-3456789",
            "confidence": 0.95,
            "extraction_notes": "High quality extraction"
        }'''
        
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        extractor = W9Extractor()
        result = extractor._extract_from_text("Sample W9 text")
        
        assert isinstance(result, W9ExtractionResult)
        assert result.name == "John Doe"
        assert result.business_name == "Doe Enterprises"
        assert result.state == "IN"
        assert result.confidence == 0.95

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_extract_from_text_api_error(self, mock_openai):
        """Test extraction from text with API error."""
        # Mock OpenAI to raise an exception
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_openai.return_value = mock_client
        
        extractor = W9Extractor()
        result = extractor._extract_from_text("Sample W9 text")
        
        # Should return a result with low confidence
        assert isinstance(result, W9ExtractionResult)
        assert result.confidence == 0.0
        assert result.name == "Unknown"
        assert "API Error" in result.extraction_notes

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_extract_from_image_success(self, mock_openai, tmp_path):
        """Test successful extraction from image."""
        # Create a dummy image file
        test_image = tmp_path / "test.jpg"
        test_image.write_bytes(b"fake image content")
        
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = '''{
            "name": "Jane Smith",
            "business_type": "C Corporation",
            "city": "Chicago",
            "state": "IL",
            "confidence": 0.88
        }'''
        
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        extractor = W9Extractor()
        result = extractor._extract_from_image(test_image)
        
        assert isinstance(result, W9ExtractionResult)
        assert result.name == "Jane Smith"
        assert result.state == "IL"
        assert result.confidence == 0.88

    @patch('src.extractors.w9_extractor.OpenAI')
    @patch('src.extractors.w9_extractor.PyPDF2')
    def test_extract_from_pdf_with_text(self, mock_pypdf2, mock_openai, tmp_path):
        """Test extraction from PDF with extractable text."""
        # Create a dummy PDF file
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_bytes(b"fake pdf content")
        
        # Mock PDF reader
        mock_page = Mock()
        mock_page.extract_text.return_value = "Sample W9 text content"
        mock_reader = Mock()
        mock_reader.pages = [mock_page]
        mock_pypdf2.PdfReader.return_value = mock_reader
        
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = '''{
            "name": "Bob Johnson",
            "business_type": "Partnership",
            "confidence": 0.90
        }'''
        
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        extractor = W9Extractor()
        result = extractor._extract_from_pdf(test_pdf)
        
        assert isinstance(result, W9ExtractionResult)
        assert result.name == "Bob Johnson"
        assert result.confidence == 0.90

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_extract_from_file_unsupported_type(self, mock_openai, tmp_path):
        """Test extraction from unsupported file type."""
        test_file = tmp_path / "test.txt"
        test_file.write_bytes(b"test content")
        
        extractor = W9Extractor()
        
        with pytest.raises(ValueError, match="Unsupported file type"):
            extractor.extract_from_file(test_file)

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_extract_from_file_not_found(self, mock_openai):
        """Test extraction from non-existent file."""
        extractor = W9Extractor()
        
        with pytest.raises(FileNotFoundError):
            extractor.extract_from_file(Path("/nonexistent/file.pdf"))

    @patch('src.extractors.w9_extractor.OpenAI')
    def test_encode_image(self, mock_openai, tmp_path):
        """Test image encoding to base64."""
        test_image = tmp_path / "test.jpg"
        test_content = b"fake image content"
        test_image.write_bytes(test_content)
        
        extractor = W9Extractor()
        encoded = extractor._encode_image(test_image)
        
        import base64
        decoded = base64.b64decode(encoded)
        assert decoded == test_content

