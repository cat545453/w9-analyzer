"""Unit tests for database models."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from src.models import (
    W9Form,
    W9FormCreate,
    W9FormResponse,
    W9ExtractionResult,
    BusinessTypeEnum,
)


class TestBusinessTypeEnum:
    """Tests for BusinessTypeEnum."""

    def test_all_business_types_exist(self):
        """Test that all expected business types are defined."""
        expected_types = [
            "INDIVIDUAL",
            "C_CORPORATION",
            "S_CORPORATION",
            "PARTNERSHIP",
            "TRUST_ESTATE",
            "LLC_C",
            "LLC_S",
            "LLC_P",
            "LLC_SINGLE",
            "OTHER",
            "UNKNOWN",
        ]
        
        for type_name in expected_types:
            assert hasattr(BusinessTypeEnum, type_name)

    def test_business_type_values(self):
        """Test that business type enum values are correctly set."""
        assert BusinessTypeEnum.INDIVIDUAL.value == "Individual/Sole Proprietor"
        assert BusinessTypeEnum.C_CORPORATION.value == "C Corporation"
        assert BusinessTypeEnum.LLC_SINGLE.value == "LLC - Single Member"


class TestW9FormCreate:
    """Tests for W9FormCreate Pydantic model."""

    def test_valid_w9_form_create(self):
        """Test creating a valid W9FormCreate instance."""
        data = {
            "name": "John Doe",
            "business_name": "Doe Enterprises",
            "business_type": BusinessTypeEnum.LLC_SINGLE,
            "address_line1": "123 Main St",
            "city": "Indianapolis",
            "state": "IN",
            "zip_code": "46204",
            "tin": "12-3456789",
        }
        
        form = W9FormCreate(**data)
        
        assert form.name == "John Doe"
        assert form.business_name == "Doe Enterprises"
        assert form.business_type == BusinessTypeEnum.LLC_SINGLE
        assert form.state == "IN"

    def test_w9_form_create_minimal(self):
        """Test creating W9FormCreate with minimal required fields."""
        form = W9FormCreate(
            name="Jane Smith",
            business_type=BusinessTypeEnum.INDIVIDUAL,
        )
        
        assert form.name == "Jane Smith"
        assert form.business_type == BusinessTypeEnum.INDIVIDUAL
        assert form.business_name is None
        assert form.state is None

    def test_w9_form_create_invalid_name(self):
        """Test that empty name raises validation error."""
        with pytest.raises(ValidationError):
            W9FormCreate(
                name="",
                business_type=BusinessTypeEnum.INDIVIDUAL,
            )

    def test_w9_form_create_invalid_state_length(self):
        """Test that invalid state length raises validation error."""
        with pytest.raises(ValidationError):
            W9FormCreate(
                name="John Doe",
                business_type=BusinessTypeEnum.INDIVIDUAL,
                state="IND",  # Should be 2 characters
            )

    def test_w9_form_create_max_lengths(self):
        """Test field max lengths."""
        # Test name max length (255)
        long_name = "A" * 256
        with pytest.raises(ValidationError):
            W9FormCreate(
                name=long_name,
                business_type=BusinessTypeEnum.INDIVIDUAL,
            )


class TestW9FormResponse:
    """Tests for W9FormResponse Pydantic model."""

    def test_w9_form_response_includes_id_and_timestamp(self):
        """Test that W9FormResponse includes additional fields."""
        data = {
            "id": 1,
            "name": "John Doe",
            "business_type": BusinessTypeEnum.LLC_SINGLE,
            "extracted_at": datetime.now(),
        }
        
        response = W9FormResponse(**data)
        
        assert response.id == 1
        assert response.name == "John Doe"
        assert isinstance(response.extracted_at, datetime)


class TestW9ExtractionResult:
    """Tests for W9ExtractionResult Pydantic model."""

    def test_valid_extraction_result(self):
        """Test creating a valid W9ExtractionResult."""
        result = W9ExtractionResult(
            name="Alice Johnson",
            business_name="Johnson LLC",
            business_type="LLC - Single Member",
            address_line1="456 Oak Ave",
            city="Chicago",
            state="IL",
            zip_code="60601",
            tin="98-7654321",
            confidence=0.95,
        )
        
        assert result.name == "Alice Johnson"
        assert result.confidence == 0.95
        assert result.state == "IL"

    def test_extraction_result_minimal(self):
        """Test extraction result with minimal fields."""
        result = W9ExtractionResult(
            name="Bob Smith",
            business_type="Individual/Sole Proprietor",
            confidence=0.5,
        )
        
        assert result.name == "Bob Smith"
        assert result.confidence == 0.5
        assert result.city is None
        assert result.state is None

    def test_extraction_result_confidence_bounds(self):
        """Test that confidence must be between 0.0 and 1.0."""
        # Test confidence > 1.0
        with pytest.raises(ValidationError):
            W9ExtractionResult(
                name="Test",
                business_type="Individual/Sole Proprietor",
                confidence=1.5,
            )
        
        # Test confidence < 0.0
        with pytest.raises(ValidationError):
            W9ExtractionResult(
                name="Test",
                business_type="Individual/Sole Proprietor",
                confidence=-0.1,
            )
        
        # Test valid bounds
        result1 = W9ExtractionResult(
            name="Test",
            business_type="Individual/Sole Proprietor",
            confidence=0.0,
        )
        assert result1.confidence == 0.0
        
        result2 = W9ExtractionResult(
            name="Test",
            business_type="Individual/Sole Proprietor",
            confidence=1.0,
        )
        assert result2.confidence == 1.0


class TestW9FormModel:
    """Tests for W9Form SQLAlchemy model."""

    def test_w9_form_creation(self, test_db):
        """Test creating and storing a W9Form in database."""
        form = W9Form(
            name="Test Person",
            business_type="C Corporation",
            state="CA",
            file_hash="test_hash",
        )
        
        test_db.add(form)
        test_db.commit()
        test_db.refresh(form)
        
        assert form.id is not None
        assert form.name == "Test Person"
        assert form.extracted_at is not None

    def test_w9_form_unique_hash_constraint(self, test_db):
        """Test that file_hash must be unique."""
        form1 = W9Form(
            name="Person 1",
            business_type="Individual/Sole Proprietor",
            file_hash="duplicate_hash",
        )
        
        form2 = W9Form(
            name="Person 2",
            business_type="C Corporation",
            file_hash="duplicate_hash",
        )
        
        test_db.add(form1)
        test_db.commit()
        
        test_db.add(form2)
        with pytest.raises(Exception):  # Should raise IntegrityError
            test_db.commit()

    def test_w9_form_repr(self, test_db):
        """Test string representation of W9Form."""
        form = W9Form(
            name="Test Person",
            business_type="LLC - Single Member",
            state="TX",
            file_hash="test_hash",
        )
        
        test_db.add(form)
        test_db.commit()
        test_db.refresh(form)
        
        repr_str = repr(form)
        assert "W9Form" in repr_str
        assert "Test Person" in repr_str
        assert "TX" in repr_str

