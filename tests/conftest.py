"""Pytest configuration and fixtures."""

import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.models import Base, W9Form
from src.database import DatabaseManager
from src.api.main import app, get_db


# Test database URL
TEST_DATABASE_URL = "sqlite:///./test_w9_data.db"


@pytest.fixture(scope="function")
def test_db():
    """Create a test database and session."""
    # Create test database
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    session = TestSessionLocal()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(bind=engine)
    
    # Remove test database file
    if os.path.exists("test_w9_data.db"):
        os.remove("test_w9_data.db")


@pytest.fixture(scope="function")
def test_client(test_db):
    """Create a test client with database override."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_w9_form(test_db):
    """Create a sample W9 form for testing."""
    form = W9Form(
        name="John Doe",
        business_name="Doe Enterprises",
        business_type="LLC - Single Member",
        address_line1="123 Main St",
        address_line2="Suite 100",
        city="Indianapolis",
        state="IN",
        zip_code="46204",
        tin="12-3456789",
        file_hash="test_hash_123",
    )
    test_db.add(form)
    test_db.commit()
    test_db.refresh(form)
    return form


@pytest.fixture
def multiple_w9_forms(test_db):
    """Create multiple W9 forms for testing."""
    forms = [
        W9Form(
            name="Alice Smith",
            business_type="LLC - Single Member",
            city="Indianapolis",
            state="IN",
            file_hash="hash1",
        ),
        W9Form(
            name="Bob Johnson",
            business_type="C Corporation",
            city="Chicago",
            state="IL",
            file_hash="hash2",
        ),
        W9Form(
            name="Carol Williams",
            business_type="LLC - Single Member",
            city="Fort Wayne",
            state="IN",
            file_hash="hash3",
        ),
        W9Form(
            name="David Brown",
            business_type="S Corporation",
            city="Los Angeles",
            state="CA",
            file_hash="hash4",
        ),
        W9Form(
            name="Eve Davis",
            business_type="LLC - Partnership",
            city="Indianapolis",
            state="IN",
            file_hash="hash5",
        ),
    ]
    
    for form in forms:
        test_db.add(form)
    test_db.commit()
    
    return forms

