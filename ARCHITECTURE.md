# W9 Analyzer Architecture

## Overview

W9 Analyzer is designed as a modular, production-ready system for extracting, storing, and analyzing IRS W-9 tax forms. The architecture follows clean code principles and separates concerns into distinct layers.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                          │
├───────────────────┬──────────────────┬──────────────────────┤
│   Web Browser     │   CLI Client     │   API Client         │
│   (Swagger UI)    │   (Terminal)     │   (curl/httpx)       │
└───────────────────┴──────────────────┴──────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Layer (FastAPI)                       │
├─────────────────────────────────────────────────────────────┤
│  • Upload Endpoints      • Query Endpoints                   │
│  • Analytics Endpoints   • Health Check                      │
│  • Request Validation    • Error Handling                    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   Service Layer                              │
├─────────────────────────────────────────────────────────────┤
│  • QueryService:  Data aggregation, filtering, analytics    │
│  • Natural language question answering                       │
│  • Business logic and data transformation                    │
└─────────────────────────────────────────────────────────────┘
                            │
           ┌────────────────┴─────────────────┐
           ▼                                   ▼
┌──────────────────────┐          ┌──────────────────────────┐
│   Extractor Layer    │          │    Database Layer        │
├──────────────────────┤          ├──────────────────────────┤
│ • W9Extractor        │          │ • SQLAlchemy ORM         │
│ • PDF Processing     │          │ • Connection Management  │
│ • Image Processing   │          │ • Transaction Handling   │
│ • OpenAI Integration │◄─────────│ • Models & Schema        │
└──────────────────────┘   Store  └──────────────────────────┘
           │                                   │
           ▼                                   ▼
┌──────────────────────┐          ┌──────────────────────────┐
│   External APIs      │          │   Database               │
├──────────────────────┤          ├──────────────────────────┤
│ • OpenAI GPT-4       │          │ • SQLite (dev)           │
│ • GPT-4 Vision       │          │ • PostgreSQL (prod)      │
└──────────────────────┘          │ • MySQL (prod)           │
                                  └──────────────────────────┘
```

## Layer Details

### 1. API Layer (`src/api/`)

**Responsibilities:**
- HTTP request/response handling
- Input validation using Pydantic
- File upload management
- Error handling and logging
- OpenAPI documentation generation

**Key Components:**
- `main.py`: FastAPI application setup, endpoint definitions
- Route handlers for upload, query, analytics operations
- Dependency injection for database sessions

**Technologies:**
- FastAPI for REST API
- Pydantic for data validation
- Uvicorn as ASGI server

### 2. Service Layer (`src/services/`)

**Responsibilities:**
- Business logic implementation
- Data aggregation and transformation
- Complex queries and analytics
- Natural language question interpretation

**Key Components:**
- `QueryService`: Main service for querying W9 data
  - `count_by_business_type()`: Aggregate by business type
  - `count_by_state()`: Aggregate by geographic location
  - `search_by_name()`: Full-text name search
  - `answer_question()`: Natural language query processing
  - `get_summary_statistics()`: Overall statistics

**Design Patterns:**
- Service pattern for business logic encapsulation
- Repository pattern (via SQLAlchemy)

### 3. Extractor Layer (`src/extractors/`)

**Responsibilities:**
- W9 form data extraction
- File format handling (PDF, images)
- OpenAI API integration
- Data normalization and validation

**Key Components:**
- `W9Extractor`: Main extraction class
  - `extract_from_file()`: Entry point for extraction
  - `_extract_from_pdf()`: PDF-specific extraction
  - `_extract_from_image()`: Image-specific extraction
  - `_extract_from_text()`: Text-based extraction
  - `_normalize_business_type()`: Business type standardization

**Technologies:**
- OpenAI GPT-4 Vision for image analysis
- OpenAI GPT-4 Turbo for text extraction
- PyPDF2 for PDF text extraction
- Pillow for image handling

**Extraction Pipeline:**
```
Input File → File Type Detection → Extraction Method Selection
    │                                        │
    ├─ PDF → Text Extraction → GPT-4 Turbo  │
    ├─ Image → Base64 Encode → GPT-4 Vision │
    │                                        │
    └──────────────────┬────────────────────┘
                       ▼
               JSON Response → Validation → W9ExtractionResult
```

### 4. Database Layer (`src/database.py`, `src/models.py`)

**Responsibilities:**
- Database connection management
- ORM model definitions
- Session lifecycle management
- Schema migrations (via Alembic)

**Key Components:**
- `DatabaseManager`: Connection and session management
  - `get_session()`: Context manager for sessions
  - `create_tables()`: Schema initialization
- `W9Form`: SQLAlchemy model for W9 data
- Pydantic models for validation and serialization

**Database Schema:**
```sql
CREATE TABLE w9_forms (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    business_name VARCHAR(255),
    business_type VARCHAR(50) NOT NULL,
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),
    tin VARCHAR(20),
    exempt_payee_code VARCHAR(10),
    exemption_code VARCHAR(10),
    file_path VARCHAR(500),
    file_hash VARCHAR(64) UNIQUE,
    extracted_at TIMESTAMP,
    raw_extraction TEXT,
    
    INDEX idx_name (name),
    INDEX idx_business_type (business_type),
    INDEX idx_state (state),
    INDEX idx_city (city),
    INDEX idx_business_location (business_type, state),
    UNIQUE INDEX idx_file_hash (file_hash)
);
```

### 5. Configuration Layer (`src/config.py`, `src/logger.py`)

**Responsibilities:**
- Environment variable management
- Logging configuration
- Application settings

**Key Components:**
- `Settings`: Pydantic settings with environment variable loading
- `setup_logging()`: Structured logging configuration

## Data Flow

### Upload Flow

```
1. Client uploads W9 form (PDF/image)
2. API validates file type and size
3. File saved temporarily
4. W9Extractor processes file:
   a. Computes file hash
   b. Extracts text/image content
   c. Calls OpenAI API
   d. Parses and validates response
5. Database checks for duplicates (by hash)
6. W9Form record created and stored
7. Response returned to client
8. Temporary file cleaned up
```

### Query Flow

```
1. Client submits query (via API or CLI)
2. QueryService receives request
3. Builds SQLAlchemy query with filters
4. Executes query against database
5. Transforms results (if needed)
6. Returns formatted response
```

### Natural Language Query Flow

```
1. Client asks question: "How many LLCs in Indiana?"
2. answer_question() parses question:
   a. Identifies entity type (LLC)
   b. Identifies location (Indiana → IN)
3. Executes appropriate database query
4. Formats response with answer and data
5. Returns to client
```

## Design Decisions

### 1. Why FastAPI?

- **Performance**: Async support, high throughput
- **Developer Experience**: Automatic API documentation, type checking
- **Standards**: OpenAPI/JSON Schema compliance
- **Modern**: Built on Starlette and Pydantic

### 2. Why SQLAlchemy?

- **Flexibility**: Supports multiple databases
- **ORM**: Object-relational mapping for clean code
- **Mature**: Well-tested, extensive community
- **Migrations**: Integration with Alembic

### 3. Why OpenAI?

- **Accuracy**: GPT-4 provides high-quality extraction
- **Flexibility**: Handles various W9 form formats
- **Vision Support**: Can process both text and images
- **Structured Output**: JSON mode for reliable parsing

### 4. File Hash for Deduplication

- **Efficiency**: Prevents processing duplicates
- **Integrity**: Ensures unique forms
- **Performance**: Indexed for fast lookup

### 5. Indexed Database Columns

- **Query Performance**: Fast filtering and aggregation
- **Common Patterns**: Optimized for typical queries
- **Composite Index**: (business_type, state) for common combination

## Scalability Considerations

### Current Architecture (Small-Medium Scale)

- Single server deployment
- SQLite/PostgreSQL database
- Synchronous OpenAI API calls
- In-memory processing

**Handles:**
- Thousands of forms
- Dozens of concurrent users
- Up to 100 requests/minute

### Future Scaling Options

1. **Horizontal Scaling**
   - Multiple API instances behind load balancer
   - Shared PostgreSQL/MySQL database
   - Redis for caching frequent queries

2. **Async Processing**
   - Celery task queue for extraction
   - Background workers for batch processing
   - WebSocket for progress updates

3. **Caching Layer**
   - Redis for query results
   - CDN for static content
   - Database query result caching

4. **Database Optimization**
   - Read replicas for analytics
   - Partitioning by date/state
   - Materialized views for aggregations

5. **File Storage**
   - S3/Cloud Storage for uploaded files
   - Pre-signed URLs for downloads
   - CDN for serving files

## Security Architecture

### Current Implementation

- Environment variable-based secrets
- File type validation
- SQL injection prevention (ORM)
- Input validation (Pydantic)

### Production Recommendations

1. **Authentication & Authorization**
   - JWT tokens for API access
   - Role-based access control (RBAC)
   - API key management

2. **Data Protection**
   - TIN/SSN encryption at rest
   - HTTPS/TLS for transport
   - Secure file upload/download

3. **Rate Limiting**
   - Per-user/IP rate limits
   - DDoS protection
   - Cost control for OpenAI API

4. **Audit Logging**
   - User action tracking
   - Access logs
   - Compliance reporting

## Testing Architecture

### Test Pyramid

```
        ┌─────────────┐
        │   E2E Tests │  ← Few, critical paths
        ├─────────────┤
        │Integration  │  ← API endpoints, DB queries
        ├─────────────┤
        │ Unit Tests  │  ← Most tests, all components
        └─────────────┘
```

### Test Structure

- **Unit Tests**: Each component tested in isolation
- **Integration Tests**: API endpoints with test database
- **Fixtures**: Reusable test data in `conftest.py`
- **Mocking**: OpenAI API calls mocked in tests
- **Coverage**: 80%+ code coverage target

## Monitoring & Observability

### Logging

- Structured JSON logs
- Multiple log levels (DEBUG, INFO, WARNING, ERROR)
- File and console output
- Contextual information (request IDs, user IDs)

### Metrics (Recommended)

- API response times
- Database query times
- OpenAI API latency
- Error rates
- Form processing success rates

### Alerting (Recommended)

- High error rates
- Slow response times
- OpenAI API failures
- Database connection issues

## Deployment Architecture

### Development

```
Developer Machine
├── SQLite Database
├── Local File Storage
└── Uvicorn (single worker)
```

### Production (Docker)

```
Docker Compose Stack
├── w9-analyzer (API)
│   ├── Multiple workers
│   └── Health checks
├── PostgreSQL
│   ├── Persistent volume
│   └── Automated backups
└── pgAdmin (optional)
```

### Production (Cloud)

```
Load Balancer
├── API Instance 1
├── API Instance 2
└── API Instance N
    │
    ├── RDS/Cloud SQL
    ├── S3/Cloud Storage
    └── CloudWatch/Monitoring
```

## Future Enhancements

1. **Machine Learning**
   - Train custom OCR model for W9 forms
   - Confidence scoring improvements
   - Automatic error correction

2. **Advanced Analytics**
   - Time-series analysis
   - Predictive analytics
   - Data visualization dashboard

3. **Batch Processing**
   - Bulk upload support
   - Scheduled processing jobs
   - Export functionality

4. **Integration**
   - Webhooks for events
   - REST API versioning
   - GraphQL support

5. **Compliance**
   - GDPR compliance tools
   - Data retention policies
   - Audit trail enhancement

