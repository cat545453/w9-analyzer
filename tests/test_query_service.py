"""Unit tests for query service."""

import pytest
from src.services.query_service import QueryService
from src.models import W9Form, BusinessTypeEnum


class TestQueryServiceCounting:
    """Tests for counting methods in QueryService."""

    def test_count_by_business_type_all(self, test_db, multiple_w9_forms):
        """Test counting all forms by business type."""
        service = QueryService(test_db)
        counts = service.count_by_business_type()
        
        assert counts["LLC - Single Member"] == 2
        assert counts["C Corporation"] == 1
        assert counts["S Corporation"] == 1
        assert counts["LLC - Partnership"] == 1

    def test_count_by_business_type_filtered_by_state(self, test_db, multiple_w9_forms):
        """Test counting forms by business type filtered by state."""
        service = QueryService(test_db)
        counts = service.count_by_business_type(state="IN")
        
        # In Indiana: 2 LLC - Single Member, 1 LLC - Partnership
        assert counts.get("LLC - Single Member", 0) == 2
        assert counts.get("LLC - Partnership", 0) == 1
        assert counts.get("C Corporation", 0) == 0
        assert counts.get("S Corporation", 0) == 0

    def test_count_by_state_all(self, test_db, multiple_w9_forms):
        """Test counting all forms by state."""
        service = QueryService(test_db)
        counts = service.count_by_state()
        
        assert counts["IN"] == 3
        assert counts["IL"] == 1
        assert counts["CA"] == 1

    def test_count_by_state_filtered_by_business_type(self, test_db, multiple_w9_forms):
        """Test counting forms by state filtered by business type."""
        service = QueryService(test_db)
        counts = service.count_by_state(business_type="LLC - Single Member")
        
        # LLC - Single Member: 2 in IN, 0 in IL, 0 in CA
        assert counts.get("IN", 0) == 2
        assert counts.get("IL", 0) == 0
        assert counts.get("CA", 0) == 0

    def test_count_by_business_type_empty_database(self, test_db):
        """Test counting with empty database."""
        service = QueryService(test_db)
        counts = service.count_by_business_type()
        
        assert counts == {}

    def test_count_by_state_excludes_null_states(self, test_db):
        """Test that counting by state excludes null states."""
        # Add form with null state
        form = W9Form(
            name="No State Person",
            business_type="Individual/Sole Proprietor",
            state=None,
            file_hash="no_state_hash",
        )
        test_db.add(form)
        test_db.commit()
        
        service = QueryService(test_db)
        counts = service.count_by_state()
        
        assert None not in counts
        assert len(counts) == 0


class TestQueryServiceRetrieval:
    """Tests for retrieval methods in QueryService."""

    def test_get_all_forms_no_filters(self, test_db, multiple_w9_forms):
        """Test getting all forms without filters."""
        service = QueryService(test_db)
        forms = service.get_all_forms()
        
        assert len(forms) == 5

    def test_get_all_forms_with_pagination(self, test_db, multiple_w9_forms):
        """Test pagination."""
        service = QueryService(test_db)
        
        # First page
        page1 = service.get_all_forms(skip=0, limit=2)
        assert len(page1) == 2
        
        # Second page
        page2 = service.get_all_forms(skip=2, limit=2)
        assert len(page2) == 2
        
        # Third page
        page3 = service.get_all_forms(skip=4, limit=2)
        assert len(page3) == 1

    def test_get_all_forms_filter_by_business_type(self, test_db, multiple_w9_forms):
        """Test filtering by business type."""
        service = QueryService(test_db)
        forms = service.get_all_forms(business_type="LLC - Single Member")
        
        assert len(forms) == 2
        for form in forms:
            assert form.business_type == "LLC - Single Member"

    def test_get_all_forms_filter_by_state(self, test_db, multiple_w9_forms):
        """Test filtering by state."""
        service = QueryService(test_db)
        forms = service.get_all_forms(state="IN")
        
        assert len(forms) == 3
        for form in forms:
            assert form.state == "IN"

    def test_get_all_forms_filter_by_city(self, test_db, multiple_w9_forms):
        """Test filtering by city (case-insensitive)."""
        service = QueryService(test_db)
        
        # Case insensitive search
        forms = service.get_all_forms(city="indianapolis")
        assert len(forms) == 2
        
        forms = service.get_all_forms(city="INDIANAPOLIS")
        assert len(forms) == 2

    def test_get_all_forms_multiple_filters(self, test_db, multiple_w9_forms):
        """Test combining multiple filters."""
        service = QueryService(test_db)
        forms = service.get_all_forms(
            business_type="LLC - Single Member",
            state="IN"
        )
        
        assert len(forms) == 2
        for form in forms:
            assert form.business_type == "LLC - Single Member"
            assert form.state == "IN"

    def test_get_form_by_id_exists(self, test_db, sample_w9_form):
        """Test getting form by ID when it exists."""
        service = QueryService(test_db)
        form = service.get_form_by_id(sample_w9_form.id)
        
        assert form is not None
        assert form.id == sample_w9_form.id
        assert form.name == sample_w9_form.name

    def test_get_form_by_id_not_exists(self, test_db):
        """Test getting form by ID when it doesn't exist."""
        service = QueryService(test_db)
        form = service.get_form_by_id(99999)
        
        assert form is None

    def test_search_by_name_exact_match(self, test_db, multiple_w9_forms):
        """Test searching by name with exact match."""
        service = QueryService(test_db)
        forms = service.search_by_name("Alice Smith")
        
        assert len(forms) == 1
        assert forms[0].name == "Alice Smith"

    def test_search_by_name_partial_match(self, test_db, multiple_w9_forms):
        """Test searching by name with partial match."""
        service = QueryService(test_db)
        forms = service.search_by_name("Smith")
        
        assert len(forms) == 1
        assert "Smith" in forms[0].name

    def test_search_by_name_case_insensitive(self, test_db, multiple_w9_forms):
        """Test that name search is case-insensitive."""
        service = QueryService(test_db)
        
        forms_lower = service.search_by_name("alice")
        forms_upper = service.search_by_name("ALICE")
        forms_mixed = service.search_by_name("Alice")
        
        assert len(forms_lower) == len(forms_upper) == len(forms_mixed) == 1

    def test_search_by_name_with_pagination(self, test_db, multiple_w9_forms):
        """Test name search with pagination."""
        service = QueryService(test_db)
        
        # Add more forms with similar names
        for i in range(5):
            form = W9Form(
                name=f"Test Person {i}",
                business_type="Individual/Sole Proprietor",
                file_hash=f"test_hash_{i}",
            )
            test_db.add(form)
        test_db.commit()
        
        # Search with pagination
        page1 = service.search_by_name("Person", skip=0, limit=3)
        page2 = service.search_by_name("Person", skip=3, limit=3)
        
        assert len(page1) == 3
        assert len(page2) == 2


class TestQueryServiceStatistics:
    """Tests for statistics methods in QueryService."""

    def test_get_summary_statistics(self, test_db, multiple_w9_forms):
        """Test getting summary statistics."""
        service = QueryService(test_db)
        summary = service.get_summary_statistics()
        
        assert summary["total_forms"] == 5
        assert "business_type_distribution" in summary
        assert "state_distribution" in summary
        assert "top_5_states" in summary
        assert "most_common_business_type" in summary
        assert summary["total_states"] == 3
        
        # Check most common business type
        assert summary["most_common_business_type"] == "LLC - Single Member"

    def test_get_summary_statistics_empty_database(self, test_db):
        """Test summary statistics with empty database."""
        service = QueryService(test_db)
        summary = service.get_summary_statistics()
        
        assert summary["total_forms"] == 0
        assert summary["business_type_distribution"] == {}
        assert summary["state_distribution"] == {}
        assert summary["most_common_business_type"] is None

    def test_get_summary_statistics_top_5_states(self, test_db):
        """Test that top_5_states returns at most 5 states."""
        service = QueryService(test_db)
        
        # Add forms from 10 different states
        states = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA"]
        for i, state in enumerate(states):
            for j in range(i + 1):  # Add different counts per state
                form = W9Form(
                    name=f"Person {i}-{j}",
                    business_type="Individual/Sole Proprietor",
                    state=state,
                    file_hash=f"hash_{i}_{j}",
                )
                test_db.add(form)
        test_db.commit()
        
        summary = service.get_summary_statistics()
        
        # Should have at most 5 states in top_5_states
        assert len(summary["top_5_states"]) <= 5
        
        # Top state should be GA (10 forms)
        top_state = list(summary["top_5_states"].keys())[0]
        assert top_state == "GA"


class TestQueryServiceQuestionAnswering:
    """Tests for natural language question answering."""

    def test_answer_question_llc_count_by_state(self, test_db, multiple_w9_forms):
        """Test answering 'How many LLCs in state?' question."""
        service = QueryService(test_db)
        result = service.answer_question("How many LLCs are based in Indiana?")
        
        assert "answer" in result
        assert "data" in result
        assert result["data"]["count"] == 3  # 2 LLC - Single Member + 1 LLC - Partnership
        assert result["data"]["state"] == "IN"

    def test_answer_question_llc_count_with_state_code(self, test_db, multiple_w9_forms):
        """Test answering question with state code."""
        service = QueryService(test_db)
        result = service.answer_question("How many LLCs are in IL?")
        
        assert result["data"]["count"] == 0  # No LLCs in Illinois
        assert result["data"]["state"] == "IL"

    def test_answer_question_corporation_count(self, test_db, multiple_w9_forms):
        """Test answering question about corporations."""
        service = QueryService(test_db)
        result = service.answer_question("How many C corporations are in Illinois?")
        
        assert "data" in result
        assert result["data"]["business_type"] == "C Corporation"
        assert result["data"]["count"] == 1

    def test_answer_question_s_corporation(self, test_db, multiple_w9_forms):
        """Test answering question about S corporations."""
        service = QueryService(test_db)
        result = service.answer_question("How many S Corps are in California?")
        
        assert result["data"]["count"] == 1
        assert result["data"]["state"] == "CA"

    def test_answer_question_default_summary(self, test_db, multiple_w9_forms):
        """Test that unknown questions return summary."""
        service = QueryService(test_db)
        result = service.answer_question("Tell me about the data")
        
        assert "answer" in result
        assert "data" in result
        assert "total_forms" in result["data"]

    def test_answer_question_case_insensitive(self, test_db, multiple_w9_forms):
        """Test that question answering is case-insensitive."""
        service = QueryService(test_db)
        
        result1 = service.answer_question("How many LLCs are in Indiana?")
        result2 = service.answer_question("HOW MANY LLCS ARE IN INDIANA?")
        result3 = service.answer_question("how many llcs are in indiana?")
        
        assert result1["data"]["count"] == result2["data"]["count"] == result3["data"]["count"]

    def test_answer_question_with_full_state_name(self, test_db, multiple_w9_forms):
        """Test question answering with full state name."""
        service = QueryService(test_db)
        result = service.answer_question("How many LLCs are in California?")
        
        assert result["data"]["state"] == "CA"
        assert result["data"]["count"] == 0  # No LLCs in California in test data

