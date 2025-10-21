"""Query service for W9 form data analysis."""

from typing import List, Dict, Any, Optional
from collections import Counter
import time

from sqlalchemy import func, and_, text
from sqlalchemy.orm import Session

from src.models import W9Form, BusinessTypeEnum
from src.logger import logger
from src.cache import cache_result, invalidate_cache_pattern


class QueryService:
    """Service for querying and analyzing W9 form data."""

    def __init__(self, db_session: Session):
        """
        Initialize query service.
        
        Args:
            db_session: Database session
        """
        self.db_session = db_session

    @cache_result(ttl=1800)  # Cache for 30 minutes
    def count_by_business_type(
        self,
        state: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Count W9 forms by business type, optionally filtered by state.
        
        Args:
            state: Optional two-letter state code to filter by
            
        Returns:
            Dictionary mapping business type to count
            
        Example:
            >>> service.count_by_business_type(state="IN")
            {"LLC - Single Member": 5, "C Corporation": 3, ...}
        """
        try:
            query = self.db_session.query(
                W9Form.business_type,
                func.count(W9Form.id).label("count")
            )
            
            if state:
                query = query.filter(W9Form.state == state.upper())
            
            results = query.group_by(W9Form.business_type).all()
            
            counts = {business_type: count for business_type, count in results}
            logger.info(f"Counted business types by state={state}: {counts}")
            return counts
            
        except Exception as e:
            logger.error(f"Error counting by business type: {e}", exc_info=True)
            raise

    @cache_result(ttl=1800)  # Cache for 30 minutes
    def count_by_state(
        self,
        business_type: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Count W9 forms by state, optionally filtered by business type.
        
        Args:
            business_type: Optional business type to filter by
            
        Returns:
            Dictionary mapping state to count
            
        Example:
            >>> service.count_by_state(business_type="LLC - Single Member")
            {"IN": 5, "CA": 12, "NY": 8, ...}
        """
        try:
            query = self.db_session.query(
                W9Form.state,
                func.count(W9Form.id).label("count")
            )
            
            if business_type:
                query = query.filter(W9Form.business_type == business_type)
            
            # Filter out null states
            query = query.filter(W9Form.state.isnot(None))
            
            results = query.group_by(W9Form.state).all()
            
            counts = {state: count for state, count in results}
            logger.info(f"Counted states by business_type={business_type}: {counts}")
            return counts
            
        except Exception as e:
            logger.error(f"Error counting by state: {e}", exc_info=True)
            raise

    @cache_result(ttl=300)  # Cache for 5 minutes
    def get_all_forms(
        self,
        skip: int = 0,
        limit: int = 100,
        business_type: Optional[str] = None,
        state: Optional[str] = None,
        city: Optional[str] = None,
    ) -> List[W9Form]:
        """
        Get all W9 forms with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            business_type: Optional business type filter
            state: Optional state filter
            city: Optional city filter
            
        Returns:
            List of W9Form objects
        """
        try:
            query = self.db_session.query(W9Form)
            
            # Apply filters
            if business_type:
                query = query.filter(W9Form.business_type == business_type)
            if state:
                query = query.filter(W9Form.state == state.upper())
            if city:
                query = query.filter(
                    func.lower(W9Form.city) == city.lower()
                )
            
            # Apply pagination
            results = query.offset(skip).limit(limit).all()
            
            logger.info(
                f"Retrieved {len(results)} forms with filters: "
                f"business_type={business_type}, state={state}, city={city}"
            )
            return results
            
        except Exception as e:
            logger.error(f"Error getting forms: {e}", exc_info=True)
            raise

    def get_form_by_id(self, form_id: int) -> Optional[W9Form]:
        """
        Get a W9 form by its ID.
        
        Args:
            form_id: Form ID
            
        Returns:
            W9Form object or None if not found
        """
        try:
            form = self.db_session.query(W9Form).filter(
                W9Form.id == form_id
            ).first()
            
            if form:
                logger.info(f"Retrieved form with id={form_id}")
            else:
                logger.warning(f"Form not found with id={form_id}")
            
            return form
            
        except Exception as e:
            logger.error(f"Error getting form by id: {e}", exc_info=True)
            raise

    def search_by_name(
        self,
        name: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[W9Form]:
        """
        Search for W9 forms by name (case-insensitive partial match).
        
        Args:
            name: Name to search for
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of matching W9Form objects
        """
        try:
            results = self.db_session.query(W9Form).filter(
                func.lower(W9Form.name).contains(name.lower())
            ).offset(skip).limit(limit).all()
            
            logger.info(f"Found {len(results)} forms matching name='{name}'")
            return results
            
        except Exception as e:
            logger.error(f"Error searching by name: {e}", exc_info=True)
            raise

    @cache_result(ttl=900)  # Cache for 15 minutes
    def get_summary_statistics(self) -> Dict[str, Any]:
        """
        Get summary statistics about all W9 forms.
        
        Returns:
            Dictionary containing summary statistics
        """
        try:
            total_forms = self.db_session.query(func.count(W9Form.id)).scalar()
            
            # Count by business type
            business_type_counts = self.count_by_business_type()
            
            # Count by state
            state_counts = self.count_by_state()
            
            # Get top 5 states
            top_states = sorted(
                state_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
            
            # Get most common business type
            most_common_business_type = None
            if business_type_counts:
                most_common_business_type = max(
                    business_type_counts.items(),
                    key=lambda x: x[1]
                )[0]
            
            summary = {
                "total_forms": total_forms,
                "business_type_distribution": business_type_counts,
                "state_distribution": state_counts,
                "top_5_states": dict(top_states),
                "most_common_business_type": most_common_business_type,
                "total_states": len(state_counts),
            }
            
            logger.info(f"Generated summary statistics: total_forms={total_forms}")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary statistics: {e}", exc_info=True)
            raise

    def answer_question(self, question: str) -> Dict[str, Any]:
        """
        Answer natural language questions about W9 data.
        
        Args:
            question: Question to answer
            
        Returns:
            Dictionary containing answer and supporting data
            
        Example:
            >>> service.answer_question("How many LLCs are based in Indiana?")
            {"answer": "5 LLCs are based in Indiana", "data": {...}}
        """
        try:
            question_lower = question.lower()
            
            # Pattern matching for common questions
            if "how many" in question_lower and "in" in question_lower:
                # Extract state from question
                state_names = {
                    "indiana": "IN", "california": "CA", "new york": "NY",
                    "texas": "TX", "florida": "FL", "illinois": "IL",
                    "pennsylvania": "PA", "ohio": "OH", "michigan": "MI",
                    "georgia": "GA", "north carolina": "NC", "new jersey": "NJ",
                }
                
                state_code = None
                for state_name, code in state_names.items():
                    if state_name in question_lower:
                        state_code = code
                        break
                
                # Check for two-letter state code
                if not state_code:
                    import re
                    match = re.search(r'\b([A-Z]{2})\b', question)
                    if match:
                        state_code = match.group(1)
                
                # Extract business type
                business_type = None
                if "llc" in question_lower:
                    business_type_counts = self.count_by_business_type(state=state_code)
                    llc_total = sum(
                        count for btype, count in business_type_counts.items()
                        if "LLC" in btype
                    )
                    
                    state_name = state_code or "all states"
                    return {
                        "answer": f"{llc_total} LLCs are based in {state_name}",
                        "data": {
                            "count": llc_total,
                            "state": state_code,
                            "business_type": "LLC (all types)",
                            "breakdown": {
                                k: v for k, v in business_type_counts.items()
                                if "LLC" in k
                            }
                        }
                    }
                
                elif "corporation" in question_lower or "corp" in question_lower:
                    if "s corp" in question_lower or "s-corp" in question_lower:
                        business_type = BusinessTypeEnum.S_CORPORATION.value
                    elif "c corp" in question_lower or "c-corp" in question_lower:
                        business_type = BusinessTypeEnum.C_CORPORATION.value
                    
                    counts = self.count_by_business_type(state=state_code)
                    count = counts.get(business_type, 0) if business_type else sum(
                        c for bt, c in counts.items() if "Corporation" in bt
                    )
                    
                    return {
                        "answer": f"{count} corporations found",
                        "data": {
                            "count": count,
                            "state": state_code,
                            "business_type": business_type or "All corporations"
                        }
                    }
            
            # Default: return summary
            return {
                "answer": "Here's a summary of the W9 data",
                "data": self.get_summary_statistics()
            }
            
        except Exception as e:
            logger.error(f"Error answering question: {e}", exc_info=True)
            return {
                "answer": f"Error processing question: {str(e)}",
                "data": {}
            }

