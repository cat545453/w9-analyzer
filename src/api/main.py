"""FastAPI application for W9 Analyzer."""

import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import (
    FastAPI,
    File,
    UploadFile,
    Depends,
    HTTPException,
    Query,
    status,
    Request,
)
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy.orm import Session

from src.config import settings
from src.database import db_manager
from src.extractors import W9Extractor
from src.models import (
    W9Form,
    W9FormCreate,
    W9FormResponse,
    BusinessTypeEnum,
)
from src.services import QueryService
from src.tasks import task_manager
from src.monitoring import performance_monitor
from src.logger import logger

# Rate limiter setup
limiter = Limiter(key_func=get_remote_address)

# Initialize FastAPI app
app = FastAPI(
    title="W9 Analyzer API",
    description="Production-ready W9 form analysis system",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Initialize database tables on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    try:
        db_manager.create_tables()
        logger.info("W9 Analyzer API started successfully")
    except Exception as e:
        logger.error(f"Error during startup: {e}", exc_info=True)
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("W9 Analyzer API shutting down")


# Dependency to get database session
def get_db():
    """Dependency for database sessions."""
    session = db_manager.SessionLocal()
    try:
        yield session
    finally:
        session.close()


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Basic health check endpoint.
    
    Returns:
        Basic health status information
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "W9 Analyzer API",
        "version": "2.0.0"
    }


# Detailed health check endpoint
@app.get(
    "/health/detailed",
    response_model=Dict[str, Any],
    tags=["Health"]
)
@limiter.limit("10/minute")  # Rate limit detailed health checks
async def detailed_health_check(request: Request):
    """
    Detailed health check endpoint with system metrics.
    
    Returns:
        Comprehensive health status information
    """
    try:
        health_info = performance_monitor.get_detailed_health()
        return health_info
    except Exception as e:
        logger.error(f"Error in detailed health check: {e}", exc_info=True)
        return {
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "service": "W9 Analyzer API",
            "version": "2.0.0",
            "error": str(e)
        }


# Metrics endpoint
@app.get(
    "/metrics",
    response_model=Dict[str, Any],
    tags=["Monitoring"]
)
@limiter.limit("20/minute")  # Rate limit metrics endpoint
async def get_metrics(request: Request):
    """
    Get system metrics.
    
    Returns:
        System performance metrics
    """
    try:
        metrics = performance_monitor.get_system_metrics()
        return {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics
        }
    except Exception as e:
        logger.error(f"Error getting metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting metrics: {str(e)}"
        )


# Upload and process W9 form
@app.post(
    "/w9/upload",
    response_model=W9FormResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["W9 Forms"]
)
@limiter.limit("10/minute")  # Rate limit: 10 uploads per minute
async def upload_w9_form(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload and process a W9 form (PDF or image).
    
    Args:
        file: W9 form file (PDF, JPG, PNG)
        db: Database session
        
    Returns:
        Extracted and stored W9 form data
    """
    try:
        # Validate file type
        allowed_extensions = {".pdf", ".jpg", ".jpeg", ".png", ".gif", ".bmp"}
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: {file_ext}. "
                       f"Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Save uploaded file temporarily
        temp_dir = Path("temp_uploads")
        temp_dir.mkdir(exist_ok=True)
        temp_file_path = temp_dir / file.filename
        
        with open(temp_file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"Received file: {file.filename}")
        
        # Extract W9 data
        extractor = W9Extractor()
        extraction_result, file_hash = extractor.extract_from_file(temp_file_path)
        
        # Check if form already exists
        existing_form = db.query(W9Form).filter(
            W9Form.file_hash == file_hash
        ).first()
        
        if existing_form:
            logger.warning(f"Duplicate form detected: {file_hash}")
            # Clean up temp file
            temp_file_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This W9 form has already been processed"
            )
        
        # Create W9 form record
        w9_data = W9FormCreate(
            name=extraction_result.name,
            business_name=extraction_result.business_name,
            business_type=extraction_result.business_type,
            address_line1=extraction_result.address_line1,
            address_line2=extraction_result.address_line2,
            city=extraction_result.city,
            state=extraction_result.state,
            zip_code=extraction_result.zip_code,
            tin=extraction_result.tin,
            exempt_payee_code=extraction_result.exempt_payee_code,
            exemption_code=extraction_result.exemption_code,
            file_path=str(temp_file_path),
            file_hash=file_hash,
            raw_extraction=json.dumps(extraction_result.model_dump()),
        )
        
        db_form = W9Form(**w9_data.model_dump())
        db.add(db_form)
        db.commit()
        db.refresh(db_form)
        
        logger.info(f"Successfully processed and stored W9 form: {db_form.id}")
        
        return W9FormResponse.model_validate(db_form)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing W9 form: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing W9 form: {str(e)}"
        )


# Get all W9 forms with filtering
@app.get(
    "/w9/forms",
    response_model=List[W9FormResponse],
    tags=["W9 Forms"]
)
@limiter.limit("100/minute")  # Rate limit: 100 requests per minute
async def get_w9_forms(
    request: Request,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum records to return"),
    business_type: Optional[str] = Query(None, description="Filter by business type"),
    state: Optional[str] = Query(None, max_length=2, description="Filter by state"),
    city: Optional[str] = Query(None, description="Filter by city"),
    db: Session = Depends(get_db)
):
    """
    Get all W9 forms with optional filtering and pagination.
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        business_type: Optional business type filter
        state: Optional state filter (2-letter code)
        city: Optional city filter
        db: Database session
        
    Returns:
        List of W9 forms
    """
    try:
        query_service = QueryService(db)
        forms = query_service.get_all_forms(
            skip=skip,
            limit=limit,
            business_type=business_type,
            state=state,
            city=city
        )
        
        return [W9FormResponse.model_validate(form) for form in forms]
        
    except Exception as e:
        logger.error(f"Error retrieving forms: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving forms: {str(e)}"
        )


# Get W9 form by ID
@app.get(
    "/w9/forms/{form_id}",
    response_model=W9FormResponse,
    tags=["W9 Forms"]
)
async def get_w9_form(
    form_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a W9 form by its ID.
    
    Args:
        form_id: Form ID
        db: Database session
        
    Returns:
        W9 form data
    """
    try:
        query_service = QueryService(db)
        form = query_service.get_form_by_id(form_id)
        
        if not form:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Form with ID {form_id} not found"
            )
        
        return W9FormResponse.model_validate(form)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving form: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving form: {str(e)}"
        )


# Search W9 forms by name
@app.get(
    "/w9/search",
    response_model=List[W9FormResponse],
    tags=["W9 Forms"]
)
async def search_w9_forms(
    name: str = Query(..., min_length=1, description="Name to search for"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """
    Search for W9 forms by name (case-insensitive partial match).
    
    Args:
        name: Name to search for
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List of matching W9 forms
    """
    try:
        query_service = QueryService(db)
        forms = query_service.search_by_name(name, skip=skip, limit=limit)
        
        return [W9FormResponse.model_validate(form) for form in forms]
        
    except Exception as e:
        logger.error(f"Error searching forms: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching forms: {str(e)}"
        )


# Analytics: Count by business type
@app.get(
    "/analytics/business-types",
    response_model=Dict[str, int],
    tags=["Analytics"]
)
async def count_by_business_type(
    state: Optional[str] = Query(None, max_length=2, description="Filter by state"),
    db: Session = Depends(get_db)
):
    """
    Count W9 forms by business type, optionally filtered by state.
    
    Args:
        state: Optional state filter (2-letter code)
        db: Database session
        
    Returns:
        Dictionary mapping business type to count
    """
    try:
        query_service = QueryService(db)
        counts = query_service.count_by_business_type(state=state)
        return counts
        
    except Exception as e:
        logger.error(f"Error counting by business type: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error counting by business type: {str(e)}"
        )


# Analytics: Count by state
@app.get(
    "/analytics/states",
    response_model=Dict[str, int],
    tags=["Analytics"]
)
async def count_by_state(
    business_type: Optional[str] = Query(None, description="Filter by business type"),
    db: Session = Depends(get_db)
):
    """
    Count W9 forms by state, optionally filtered by business type.
    
    Args:
        business_type: Optional business type filter
        db: Database session
        
    Returns:
        Dictionary mapping state to count
    """
    try:
        query_service = QueryService(db)
        counts = query_service.count_by_state(business_type=business_type)
        return counts
        
    except Exception as e:
        logger.error(f"Error counting by state: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error counting by state: {str(e)}"
        )


# Analytics: Summary statistics
@app.get(
    "/analytics/summary",
    response_model=Dict[str, Any],
    tags=["Analytics"]
)
async def get_summary(db: Session = Depends(get_db)):
    """
    Get summary statistics about all W9 forms.
    
    Args:
        db: Database session
        
    Returns:
        Summary statistics
    """
    try:
        query_service = QueryService(db)
        summary = query_service.get_summary_statistics()
        return summary
        
    except Exception as e:
        logger.error(f"Error generating summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )


# Analytics: Answer natural language questions
@app.post(
    "/analytics/query",
    response_model=Dict[str, Any],
    tags=["Analytics"]
)
async def answer_question(
    question: str = Query(..., min_length=1, description="Question to answer"),
    db: Session = Depends(get_db)
):
    """
    Answer natural language questions about W9 data.
    
    Args:
        question: Question to answer (e.g., "How many LLCs are based in Indiana?")
        db: Database session
        
    Returns:
        Answer and supporting data
    """
    try:
        query_service = QueryService(db)
        result = query_service.answer_question(question)
        return result
        
    except Exception as e:
        logger.error(f"Error answering question: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error answering question: {str(e)}"
        )


# Get available business types
@app.get(
    "/w9/business-types",
    response_model=List[str],
    tags=["W9 Forms"]
)
@limiter.limit("200/minute")
async def get_business_types(request: Request):
    """
    Get list of valid business types.
    
    Returns:
        List of business type strings
    """
    return [bt.value for bt in BusinessTypeEnum]


# Bulk upload endpoint
@app.post(
    "/w9/upload/bulk",
    response_model=Dict[str, Any],
    status_code=status.HTTP_202_ACCEPTED,
    tags=["W9 Forms"]
)
@limiter.limit("5/minute")  # Rate limit: 5 bulk uploads per minute
async def upload_w9_forms_bulk(
    request: Request,
    files: List[UploadFile] = File(...),
    max_files: int = Query(50, ge=1, le=100, description="Maximum files to process")
):
    """
    Upload and process multiple W9 forms in bulk.
    
    Args:
        files: List of W9 form files (PDF, JPG, PNG)
        max_files: Maximum number of files to process
        
    Returns:
        Task ID for tracking progress
    """
    try:
        # Validate number of files
        if len(files) > max_files:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Too many files. Maximum allowed: {max_files}"
            )
        
        # Validate file types
        allowed_extensions = {".pdf", ".jpg", ".jpeg", ".png", ".gif", ".bmp"}
        file_paths = []
        
        for file in files:
            file_ext = Path(file.filename).suffix.lower()
            if file_ext not in allowed_extensions:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported file type: {file_ext} for file {file.filename}"
                )
            
            # Save file temporarily
            temp_dir = Path("temp_uploads")
            temp_dir.mkdir(exist_ok=True)
            temp_file_path = temp_dir / file.filename
            
            with open(temp_file_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            file_paths.append(str(temp_file_path))
        
        # Start bulk processing
        task_id = task_manager.start_bulk_processing(file_paths)
        
        logger.info(f"Started bulk processing task {task_id} with {len(files)} files")
        
        return {
            "task_id": task_id,
            "status": "processing",
            "total_files": len(files),
            "message": f"Bulk processing started. Use task_id to track progress."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting bulk processing: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error starting bulk processing: {str(e)}"
        )


# Task status endpoint
@app.get(
    "/tasks/{task_id}",
    response_model=Dict[str, Any],
    tags=["Tasks"]
)
@limiter.limit("200/minute")
async def get_task_status(
    request: Request,
    task_id: str
):
    """
    Get status of a background task.
    
    Args:
        task_id: Task ID
        
    Returns:
        Task status information
    """
    try:
        task_status = task_manager.get_task_status(task_id)
        
        if not task_status:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task {task_id} not found"
            )
        
        return task_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting task status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting task status: {str(e)}"
        )


# List all tasks endpoint
@app.get(
    "/tasks",
    response_model=Dict[str, Dict[str, Any]],
    tags=["Tasks"]
)
@limiter.limit("100/minute")
async def list_tasks(request: Request):
    """
    List all background tasks.
    
    Returns:
        Dictionary of all tasks and their status
    """
    try:
        tasks = task_manager.list_tasks()
        return tasks
        
    except Exception as e:
        logger.error(f"Error listing tasks: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing tasks: {str(e)}"
        )

