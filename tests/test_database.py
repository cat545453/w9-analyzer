"""Unit tests for database management."""

import pytest
import os
from sqlalchemy import inspect

from src.database import DatabaseManager
from src.models import Base, W9Form


class TestDatabaseManager:
    """Tests for DatabaseManager class."""

    def test_database_manager_initialization(self):
        """Test DatabaseManager initialization."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_init.db")
        
        assert db_manager.database_url == "sqlite:///./test_init.db"
        assert db_manager.engine is not None
        assert db_manager.SessionLocal is not None
        
        # Cleanup
        if os.path.exists("test_init.db"):
            os.remove("test_init.db")

    def test_create_tables(self):
        """Test creating database tables."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_create.db")
        db_manager.create_tables()
        
        # Check that tables were created
        inspector = inspect(db_manager.engine)
        tables = inspector.get_table_names()
        
        assert "w9_forms" in tables
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_create.db"):
            os.remove("test_create.db")

    def test_drop_tables(self):
        """Test dropping database tables."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_drop.db")
        db_manager.create_tables()
        
        # Verify tables exist
        inspector = inspect(db_manager.engine)
        assert len(inspector.get_table_names()) > 0
        
        # Drop tables
        db_manager.drop_tables()
        
        # Verify tables are gone
        inspector = inspect(db_manager.engine)
        assert len(inspector.get_table_names()) == 0
        
        # Cleanup
        if os.path.exists("test_drop.db"):
            os.remove("test_drop.db")

    def test_get_session_context_manager(self):
        """Test get_session context manager."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_session.db")
        db_manager.create_tables()
        
        # Test session creation and usage
        with db_manager.get_session() as session:
            form = W9Form(
                name="Context Test",
                business_type="Individual/Sole Proprietor",
                file_hash="context_hash",
            )
            session.add(form)
        
        # Verify data was committed
        with db_manager.get_session() as session:
            forms = session.query(W9Form).all()
            assert len(forms) == 1
            assert forms[0].name == "Context Test"
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_session.db"):
            os.remove("test_session.db")

    def test_get_session_rollback_on_error(self):
        """Test that session rolls back on error."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_rollback.db")
        db_manager.create_tables()
        
        # Create a form successfully
        with db_manager.get_session() as session:
            form = W9Form(
                name="Valid Form",
                business_type="C Corporation",
                file_hash="valid_hash",
            )
            session.add(form)
        
        # Try to create form with duplicate hash (should fail)
        try:
            with db_manager.get_session() as session:
                duplicate_form = W9Form(
                    name="Duplicate Form",
                    business_type="S Corporation",
                    file_hash="valid_hash",  # Duplicate hash
                )
                session.add(duplicate_form)
        except Exception:
            pass
        
        # Verify only one form exists
        with db_manager.get_session() as session:
            forms = session.query(W9Form).all()
            assert len(forms) == 1
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_rollback.db"):
            os.remove("test_rollback.db")

    def test_get_db_dependency(self):
        """Test get_db dependency for FastAPI."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_dependency.db")
        db_manager.create_tables()
        
        # Get session via dependency
        session_gen = db_manager.get_db()
        session = next(session_gen)
        
        assert session is not None
        
        # Add data
        form = W9Form(
            name="Dependency Test",
            business_type="Partnership",
            file_hash="dependency_hash",
        )
        session.add(form)
        session.commit()
        
        # Verify data
        forms = session.query(W9Form).all()
        assert len(forms) == 1
        
        # Close session
        try:
            next(session_gen)
        except StopIteration:
            pass
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_dependency.db"):
            os.remove("test_dependency.db")


class TestW9FormTable:
    """Tests for W9Form table structure."""

    def test_w9_form_table_columns(self):
        """Test that W9Form table has all expected columns."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_columns.db")
        db_manager.create_tables()
        
        inspector = inspect(db_manager.engine)
        columns = [col["name"] for col in inspector.get_columns("w9_forms")]
        
        expected_columns = [
            "id",
            "name",
            "business_name",
            "business_type",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "zip_code",
            "tin",
            "exempt_payee_code",
            "exemption_code",
            "file_path",
            "file_hash",
            "extracted_at",
            "raw_extraction",
        ]
        
        for col in expected_columns:
            assert col in columns, f"Column {col} not found in w9_forms table"
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_columns.db"):
            os.remove("test_columns.db")

    def test_w9_form_indexes(self):
        """Test that W9Form table has proper indexes."""
        db_manager = DatabaseManager(database_url="sqlite:///./test_indexes.db")
        db_manager.create_tables()
        
        inspector = inspect(db_manager.engine)
        indexes = inspector.get_indexes("w9_forms")
        
        index_names = [idx["name"] for idx in indexes]
        
        # Check for expected indexes
        assert any("name" in str(idx) for idx in indexes)
        assert any("state" in str(idx) for idx in indexes)
        assert any("file_hash" in str(idx) for idx in indexes)
        
        # Cleanup
        db_manager.drop_tables()
        if os.path.exists("test_indexes.db"):
            os.remove("test_indexes.db")

