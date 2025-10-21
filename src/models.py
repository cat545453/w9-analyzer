"""Database models for W9 form data."""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Text,
    Index,
    CheckConstraint,
)
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, Field, ConfigDict

Base = declarative_base()


class BusinessTypeEnum(str, Enum):
    """Valid business types from W9 form."""

    INDIVIDUAL = "Individual/Sole Proprietor"
    C_CORPORATION = "C Corporation"
    S_CORPORATION = "S Corporation"
    PARTNERSHIP = "Partnership"
    TRUST_ESTATE = "Trust/Estate"
    LLC_C = "LLC - C Corporation"
    LLC_S = "LLC - S Corporation"
    LLC_P = "LLC - Partnership"
    LLC_SINGLE = "LLC - Single Member"
    OTHER = "Other"
    UNKNOWN = "Unknown"


class W9Form(Base):
    """SQLAlchemy model for W9 form data."""

    __tablename__ = "w9_forms"

    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Identification
    name = Column(String(255), nullable=False, index=True)
    business_name = Column(String(255), nullable=True, index=True)
    business_type = Column(String(50), nullable=False, index=True)
    
    # Address
    address_line1 = Column(String(255), nullable=True)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(2), nullable=True, index=True)
    zip_code = Column(String(10), nullable=True)
    
    # Tax Information
    tin = Column(String(20), nullable=True)  # TIN/EIN/SSN (encrypted in production)
    exempt_payee_code = Column(String(10), nullable=True)
    exemption_code = Column(String(10), nullable=True)
    
    # Metadata
    file_path = Column(String(500), nullable=True)
    file_hash = Column(String(64), nullable=True, unique=True, index=True)
    extracted_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    raw_extraction = Column(Text, nullable=True)  # JSON of raw extraction
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "state IS NULL OR LENGTH(state) = 2",
            name="state_length_check"
        ),
        Index("idx_business_location", "business_type", "state"),
        Index("idx_name_business", "name", "business_name"),
    )

    def __repr__(self) -> str:
        """String representation of W9Form."""
        return (
            f"<W9Form(id={self.id}, name='{self.name}', "
            f"business_type='{self.business_type}', state='{self.state}')>"
        )


class W9FormCreate(BaseModel):
    """Pydantic model for creating W9 form records."""

    name: str = Field(..., min_length=1, max_length=255)
    business_name: Optional[str] = Field(None, max_length=255)
    business_type: BusinessTypeEnum
    address_line1: Optional[str] = Field(None, max_length=255)
    address_line2: Optional[str] = Field(None, max_length=255)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, min_length=2, max_length=2)
    zip_code: Optional[str] = Field(None, max_length=10)
    tin: Optional[str] = Field(None, max_length=20)
    exempt_payee_code: Optional[str] = Field(None, max_length=10)
    exemption_code: Optional[str] = Field(None, max_length=10)
    file_path: Optional[str] = Field(None, max_length=500)
    file_hash: Optional[str] = Field(None, max_length=64)
    raw_extraction: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class W9FormResponse(W9FormCreate):
    """Pydantic model for W9 form responses."""

    id: int
    extracted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class W9ExtractionResult(BaseModel):
    """Result from W9 extraction process."""

    name: str
    business_name: Optional[str] = None
    business_type: str
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    tin: Optional[str] = None
    exempt_payee_code: Optional[str] = None
    exemption_code: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    extraction_notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

