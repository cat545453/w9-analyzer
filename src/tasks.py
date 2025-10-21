"""Background task processing for W9 Analyzer."""

import asyncio
import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from src.extractors.w9_extractor import W9Extractor
from src.database import db_manager
from src.models import W9Form, W9FormCreate
from src.logger import logger
from src.cache import invalidate_cache_pattern


class BackgroundTaskManager:
    """Manages background tasks for W9 processing."""
    
    def __init__(self):
        """Initialize task manager."""
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.tasks = {}  # Store task status
    
    def start_bulk_processing(
        self, 
        file_paths: List[str], 
        task_id: Optional[str] = None
    ) -> str:
        """
        Start bulk processing of W9 forms.
        
        Args:
            file_paths: List of file paths to process
            task_id: Optional task ID
            
        Returns:
            Task ID for tracking
        """
        if task_id is None:
            task_id = str(uuid.uuid4())
        
        # Initialize task status
        self.tasks[task_id] = {
            "status": "running",
            "total_files": len(file_paths),
            "processed_files": 0,
            "successful_extractions": 0,
            "failed_extractions": 0,
            "results": [],
            "start_time": asyncio.get_event_loop().time(),
            "errors": []
        }
        
        # Submit task to executor
        future = self.executor.submit(self._process_files_bulk, file_paths, task_id)
        future.add_done_callback(lambda f: self._task_completed(task_id))
        
        logger.info(f"Started bulk processing task {task_id} with {len(file_paths)} files")
        return task_id
    
    def _process_files_bulk(self, file_paths: List[str], task_id: str):
        """
        Process multiple files in parallel.
        
        Args:
            file_paths: List of file paths
            task_id: Task ID
        """
        extractor = W9Extractor()
        
        # Process files in parallel with limited concurrency
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(self._process_single_file, extractor, file_path): file_path
                for file_path in file_paths
            }
            
            for future in as_completed(futures):
                file_path = futures[future]
                try:
                    result = future.result()
                    self._update_task_progress(task_id, file_path, result)
                except Exception as e:
                    logger.error(f"Error processing {file_path}: {e}")
                    self._update_task_progress(task_id, file_path, None, str(e))
        
        # Mark task as completed
        self.tasks[task_id]["status"] = "completed"
        self.tasks[task_id]["end_time"] = asyncio.get_event_loop().time()
        
        # Invalidate relevant caches
        invalidate_cache_pattern("count_by_*")
        invalidate_cache_pattern("get_summary_*")
        
        logger.info(f"Completed bulk processing task {task_id}")
    
    def _process_single_file(self, extractor: W9Extractor, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Process a single file.
        
        Args:
            extractor: W9 extractor instance
            file_path: Path to file
            
        Returns:
            Extraction result or None
        """
        try:
            result, file_hash = extractor.extract_from_file(file_path)
            
            # Check if form already exists
            with db_manager.get_session() as session:
                existing_form = session.query(W9Form).filter(
                    W9Form.file_hash == file_hash
                ).first()
                
                if existing_form:
                    return {
                        "status": "duplicate",
                        "file_hash": file_hash,
                        "existing_id": existing_form.id
                    }
                
                # Create new form
                form_data = W9FormCreate(
                    name=result.name,
                    business_name=result.business_name,
                    business_type=result.business_type,
                    address_line1=result.address_line1,
                    address_line2=result.address_line2,
                    city=result.city,
                    state=result.state,
                    zip_code=result.zip_code,
                    tin=result.tin,
                    exempt_payee_code=result.exempt_payee_code,
                    exemption_code=result.exemption_code,
                    file_path=file_path,
                    file_hash=file_hash,
                    raw_extraction=json.dumps(result.model_dump()),
                )
                
                db_form = W9Form(**form_data.model_dump())
                session.add(db_form)
                session.commit()
                session.refresh(db_form)
                
                return {
                    "status": "success",
                    "file_hash": file_hash,
                    "form_id": db_form.id,
                    "extraction_result": result.model_dump()
                }
                
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            raise
    
    def _update_task_progress(
        self, 
        task_id: str, 
        file_path: str, 
        result: Optional[Dict[str, Any]], 
        error: Optional[str] = None
    ):
        """
        Update task progress.
        
        Args:
            task_id: Task ID
            file_path: File path
            result: Processing result
            error: Error message if any
        """
        if task_id not in self.tasks:
            return
        
        task = self.tasks[task_id]
        task["processed_files"] += 1
        
        if error:
            task["failed_extractions"] += 1
            task["errors"].append({"file": file_path, "error": error})
        elif result:
            if result["status"] == "success":
                task["successful_extractions"] += 1
            task["results"].append({
                "file": file_path,
                "result": result
            })
    
    def _task_completed(self, task_id: str):
        """Mark task as completed."""
        if task_id in self.tasks:
            self.tasks[task_id]["status"] = "completed"
            if "end_time" not in self.tasks[task_id]:
                self.tasks[task_id]["end_time"] = asyncio.get_event_loop().time()
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get task status.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task status dictionary or None
        """
        return self.tasks.get(task_id)
    
    def list_tasks(self) -> Dict[str, Dict[str, Any]]:
        """
        List all tasks.
        
        Returns:
            Dictionary of all tasks
        """
        return self.tasks.copy()
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            True if cancelled
        """
        if task_id in self.tasks:
            self.tasks[task_id]["status"] = "cancelled"
            return True
        return False


# Global task manager
task_manager = BackgroundTaskManager()
