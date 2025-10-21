"""Integration tests for API endpoints."""

import pytest
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import patch, Mock

from src.models import W9Form, W9ExtractionResult, BusinessTypeEnum


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    def test_health_check(self, test_client):
        """Test health check endpoint returns healthy status."""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestBusinessTypesEndpoint:
    """Tests for business types endpoint."""

    def test_get_business_types(self, test_client):
        """Test getting list of valid business types."""
        response = test_client.get("/w9/business-types")
        
        assert response.status_code == 200
        business_types = response.json()
        
        assert isinstance(business_types, list)
        assert len(business_types) > 0
        assert "Individual/Sole Proprietor" in business_types
        assert "LLC - Single Member" in business_types


class TestUploadEndpoint:
    """Tests for W9 form upload endpoint."""

    @patch('src.extractors.w9_extractor.W9Extractor.extract_from_file')
    def test_upload_w9_form_success(self, mock_extract, test_client, test_db):
        """Test successful W9 form upload."""
        # Mock extraction result
        extraction_result = W9ExtractionResult(
            name="Test Person",
            business_name="Test Company",
            business_type="LLC - Single Member",
            address_line1="123 Test St",
            city="Test City",
            state="IN",
            zip_code="12345",
            tin="12-3456789",
            confidence=0.95,
        )
        mock_extract.return_value = (extraction_result, "test_file_hash_123")
        
        # Create fake file upload
        file_content = b"fake pdf content"
        files = {"file": ("test.pdf", BytesIO(file_content), "application/pdf")}
        
        response = test_client.post("/w9/upload", files=files)
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Person"
        assert data["business_name"] == "Test Company"
        assert data["state"] == "IN"
        assert "id" in data

    def test_upload_w9_form_invalid_file_type(self, test_client):
        """Test uploading unsupported file type."""
        file_content = b"test content"
        files = {"file": ("test.txt", BytesIO(file_content), "text/plain")}
        
        response = test_client.post("/w9/upload", files=files)
        
        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]

    @patch('src.extractors.w9_extractor.W9Extractor.extract_from_file')
    def test_upload_w9_form_duplicate(self, mock_extract, test_client, test_db):
        """Test uploading duplicate W9 form."""
        extraction_result = W9ExtractionResult(
            name="Duplicate Person",
            business_type="Individual/Sole Proprietor",
            confidence=0.9,
        )
        mock_extract.return_value = (extraction_result, "duplicate_hash")
        
        # First upload
        files1 = {"file": ("test1.pdf", BytesIO(b"content"), "application/pdf")}
        response1 = test_client.post("/w9/upload", files=files1)
        assert response1.status_code == 201
        
        # Second upload with same hash
        files2 = {"file": ("test2.pdf", BytesIO(b"content"), "application/pdf")}
        response2 = test_client.post("/w9/upload", files=files2)
        assert response2.status_code == 409
        assert "already been processed" in response2.json()["detail"]

    @patch('src.extractors.w9_extractor.W9Extractor.extract_from_file')
    def test_upload_w9_form_extraction_error(self, mock_extract, test_client):
        """Test upload with extraction error."""
        mock_extract.side_effect = Exception("Extraction failed")
        
        files = {"file": ("test.pdf", BytesIO(b"content"), "application/pdf")}
        response = test_client.post("/w9/upload", files=files)
        
        assert response.status_code == 500


class TestGetFormsEndpoint:
    """Tests for getting W9 forms."""

    def test_get_all_forms(self, test_client, multiple_w9_forms):
        """Test getting all forms."""
        response = test_client.get("/w9/forms")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5

    def test_get_forms_with_pagination(self, test_client, multiple_w9_forms):
        """Test pagination."""
        response = test_client.get("/w9/forms?skip=0&limit=2")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_forms_filter_by_state(self, test_client, multiple_w9_forms):
        """Test filtering by state."""
        response = test_client.get("/w9/forms?state=IN")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        for form in data:
            assert form["state"] == "IN"

    def test_get_forms_filter_by_business_type(self, test_client, multiple_w9_forms):
        """Test filtering by business type."""
        response = test_client.get("/w9/forms?business_type=LLC - Single Member")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_forms_filter_by_city(self, test_client, multiple_w9_forms):
        """Test filtering by city."""
        response = test_client.get("/w9/forms?city=Indianapolis")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_forms_multiple_filters(self, test_client, multiple_w9_forms):
        """Test multiple filters."""
        response = test_client.get("/w9/forms?state=IN&business_type=LLC - Single Member")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2


class TestGetFormByIdEndpoint:
    """Tests for getting individual form by ID."""

    def test_get_form_by_id_exists(self, test_client, sample_w9_form):
        """Test getting form by ID when it exists."""
        response = test_client.get(f"/w9/forms/{sample_w9_form.id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_w9_form.id
        assert data["name"] == sample_w9_form.name

    def test_get_form_by_id_not_exists(self, test_client):
        """Test getting form by ID when it doesn't exist."""
        response = test_client.get("/w9/forms/99999")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]


class TestSearchEndpoint:
    """Tests for search endpoint."""

    def test_search_by_name(self, test_client, multiple_w9_forms):
        """Test searching by name."""
        response = test_client.get("/w9/search?name=Alice")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert "Alice" in data[0]["name"]

    def test_search_by_name_with_pagination(self, test_client, test_db):
        """Test search with pagination."""
        # Add multiple forms with similar names
        for i in range(10):
            form = W9Form(
                name=f"Test Person {i}",
                business_type="Individual/Sole Proprietor",
                file_hash=f"search_hash_{i}",
            )
            test_db.add(form)
        test_db.commit()
        
        response = test_client.get("/w9/search?name=Person&skip=0&limit=5")
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 5

    def test_search_requires_name_parameter(self, test_client):
        """Test that search requires name parameter."""
        response = test_client.get("/w9/search")
        
        assert response.status_code == 422  # Validation error


class TestAnalyticsBusinessTypesEndpoint:
    """Tests for business types analytics endpoint."""

    def test_count_by_business_type(self, test_client, multiple_w9_forms):
        """Test counting by business type."""
        response = test_client.get("/analytics/business-types")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["LLC - Single Member"] == 2
        assert data["C Corporation"] == 1
        assert data["S Corporation"] == 1

    def test_count_by_business_type_filtered_by_state(self, test_client, multiple_w9_forms):
        """Test counting by business type filtered by state."""
        response = test_client.get("/analytics/business-types?state=IN")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data.get("LLC - Single Member", 0) == 2
        assert data.get("LLC - Partnership", 0) == 1


class TestAnalyticsStatesEndpoint:
    """Tests for states analytics endpoint."""

    def test_count_by_state(self, test_client, multiple_w9_forms):
        """Test counting by state."""
        response = test_client.get("/analytics/states")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["IN"] == 3
        assert data["IL"] == 1
        assert data["CA"] == 1

    def test_count_by_state_filtered_by_business_type(self, test_client, multiple_w9_forms):
        """Test counting by state filtered by business type."""
        response = test_client.get("/analytics/states?business_type=LLC - Single Member")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data.get("IN", 0) == 2


class TestAnalyticsSummaryEndpoint:
    """Tests for summary analytics endpoint."""

    def test_get_summary(self, test_client, multiple_w9_forms):
        """Test getting summary statistics."""
        response = test_client.get("/analytics/summary")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["total_forms"] == 5
        assert "business_type_distribution" in data
        assert "state_distribution" in data
        assert "top_5_states" in data
        assert data["most_common_business_type"] == "LLC - Single Member"


class TestAnalyticsQueryEndpoint:
    """Tests for natural language query endpoint."""

    def test_answer_question(self, test_client, multiple_w9_forms):
        """Test answering natural language question."""
        response = test_client.post("/analytics/query?question=How many LLCs are in Indiana?")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "answer" in data
        assert "data" in data
        assert data["data"]["count"] == 3  # 2 LLC - Single Member + 1 LLC - Partnership

    def test_answer_question_requires_question_parameter(self, test_client):
        """Test that query requires question parameter."""
        response = test_client.post("/analytics/query")
        
        assert response.status_code == 422  # Validation error

