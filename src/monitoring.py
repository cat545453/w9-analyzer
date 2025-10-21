"""Monitoring and health checks for W9 Analyzer."""

import time
import psutil
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from src.config import settings
from src.logger import logger
from src.cache import cache_manager
from src.database import db_manager


class PerformanceMonitor:
    """Monitors system performance and health."""
    
    def __init__(self):
        """Initialize performance monitor."""
        self.start_time = time.time()
        self.request_count = 0
        self.error_count = 0
    
    def record_request(self, success: bool = True):
        """Record a request."""
        self.request_count += 1
        if not success:
            self.error_count += 1
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """
        Get current system metrics.
        
        Returns:
            Dictionary of system metrics
        """
        try:
            # CPU and Memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Process info
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return {
                "system": {
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory.percent,
                    "memory_available_gb": round(memory.available / (1024**3), 2),
                    "disk_percent": disk.percent,
                    "disk_free_gb": round(disk.free / (1024**3), 2),
                },
                "process": {
                    "memory_mb": round(process_memory.rss / (1024**2), 2),
                    "cpu_percent": process.cpu_percent(),
                    "threads": process.num_threads(),
                },
                "uptime_seconds": time.time() - self.start_time,
                "requests_total": self.request_count,
                "errors_total": self.error_count,
                "error_rate": self.error_count / max(self.request_count, 1) * 100,
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {"error": str(e)}
    
    def check_database_health(self) -> Dict[str, Any]:
        """
        Check database health.
        
        Returns:
            Database health information
        """
        try:
            start_time = time.time()
            
            # Test database connection
            with db_manager.get_session() as session:
                # Simple query to test connection
                from sqlalchemy import text
                result = session.execute(text("SELECT 1")).scalar()
                
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "connection_test": "passed" if result == 1 else "failed"
            }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "response_time_ms": None
            }
    
    def check_cache_health(self) -> Dict[str, Any]:
        """
        Check cache health.
        
        Returns:
            Cache health information
        """
        try:
            if not cache_manager.enabled:
                return {
                    "status": "disabled",
                    "type": "memory",
                    "test": "skipped"
                }
            
            # Test cache operations
            test_key = "health_check_test"
            test_value = {"timestamp": datetime.now().isoformat()}
            
            start_time = time.time()
            
            # Test set and get
            cache_manager.set(test_key, test_value, ttl=60)
            retrieved_value = cache_manager.get(test_key)
            cache_manager.delete(test_key)
            
            response_time = (time.time() - start_time) * 1000  # Convert to ms
            
            return {
                "status": "healthy" if retrieved_value == test_value else "unhealthy",
                "type": "redis",
                "response_time_ms": round(response_time, 2),
                "test": "passed" if retrieved_value == test_value else "failed"
            }
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "response_time_ms": None
            }
    
    def get_detailed_health(self) -> Dict[str, Any]:
        """
        Get detailed health information.
        
        Returns:
            Comprehensive health status
        """
        system_metrics = self.get_system_metrics()
        db_health = self.check_database_health()
        cache_health = self.check_cache_health()
        
        # Determine overall health
        overall_status = "healthy"
        if db_health["status"] != "healthy":
            overall_status = "degraded"
        if cache_health["status"] not in ["healthy", "disabled"]:
            overall_status = "degraded"
        if system_metrics.get("memory_percent", 0) > 90:
            overall_status = "critical"
        if system_metrics.get("cpu_percent", 0) > 95:
            overall_status = "critical"
        
        return {
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "service": "W9 Analyzer API",
            "version": "2.0.0",
            "database": db_health,
            "cache": cache_health,
            "system": system_metrics,
            "checks": {
                "database": db_health["status"] == "healthy",
                "cache": cache_health["status"] in ["healthy", "disabled"],
                "memory": system_metrics.get("memory_percent", 0) < 90,
                "cpu": system_metrics.get("cpu_percent", 0) < 95,
                "disk": system_metrics.get("disk_percent", 0) < 90,
            }
        }


# Global performance monitor
performance_monitor = PerformanceMonitor()
