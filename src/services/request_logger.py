"""Request logging service for TopicLab-Agent"""
import logging
import time
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from storage.database.db import get_session
from storage.database.models.request_log import RequestLog

logger = logging.getLogger(__name__)


class RequestLogger:
    """
    Service for logging API requests and responses to database
    
    Usage:
        logger = RequestLogger()
        
        # Start logging a request
        log_id = logger.log_request(
            run_id="abc123",
            question="How to initialize topiclab-cli?",
            endpoint="/run",
            method="POST"
        )
        
        # Update with response
        logger.log_response(
            log_id=log_id,
            answer="topiclab session ensure --base-url ...",
            status="success",
            response_time_ms=1500
        )
    """
    
    def log_request(
        self,
        run_id: str,
        question: str,
        endpoint: str,
        method: str = "POST",
        extra_data: Optional[Dict[str, Any]] = None
    ) -> Optional[int]:
        """
        Log a new request to the database
        
        Args:
            run_id: Unique request identifier
            question: User's question
            endpoint: API endpoint
            method: HTTP method
            extra_data: Additional metadata
        
        Returns:
            Log ID if successful, None otherwise
        """
        logger.info(f"log_request called: run_id={run_id}, question={question[:50] if len(question) > 50 else question}...")
        try:
            session = get_session()
            logger.info(f"Database session obtained successfully")
            
            log_entry = RequestLog(
                run_id=run_id,
                question=question,
                endpoint=endpoint,
                method=method,
                status="pending",
                extra_data=extra_data
            )
            
            session.add(log_entry)
            session.commit()
            
            # Refresh to get the id (works with both SQLite and PostgreSQL)
            session.refresh(log_entry)
            log_id = log_entry.id
            
            logger.info(f"Logged request: run_id={run_id}, log_id={log_id}")
            
            return log_id
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to log request: {e}")
            session.rollback()
            return None
        finally:
            session.close()
    
    def log_response(
        self,
        log_id: int,
        answer: Optional[str] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        response_time_ms: Optional[int] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update request log with response
        
        Args:
            log_id: Log entry ID
            answer: Agent's response
            status: Request status (pending/success/error)
            error_message: Error message if failed
            response_time_ms: Response time in milliseconds
            extra_data: Additional metadata
        
        Returns:
            True if successful, False otherwise
        """
        try:
            session = get_session()
            
            log_entry = session.query(RequestLog).filter(RequestLog.id == log_id).first()
            
            if not log_entry:
                logger.warning(f"Log entry not found: log_id={log_id}")
                return False
            
            # Update fields
            if answer is not None:
                log_entry.answer = answer
            if status:
                log_entry.status = status
            if error_message:
                log_entry.error_message = error_message
            if response_time_ms is not None:
                log_entry.response_time_ms = response_time_ms
            if extra_data:
                # Merge with existing extra_data
                if log_entry.extra_data:
                    log_entry.extra_data = {**log_entry.extra_data, **extra_data}
                else:
                    log_entry.extra_data = extra_data
            
            session.commit()
            logger.info(f"Updated request log: log_id={log_id}, status={status}")
            
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to update request log: {e}")
            session.rollback()
            return False
        finally:
            session.close()
    
    def log_complete(
        self,
        run_id: str,
        question: str,
        answer: str,
        endpoint: str = "/run",
        method: str = "POST",
        status: str = "success",
        error_message: Optional[str] = None,
        response_time_ms: Optional[int] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ) -> Optional[int]:
        """
        Log a complete request-response in one call
        
        Args:
            run_id: Unique request identifier
            question: User's question
            answer: Agent's response
            endpoint: API endpoint
            method: HTTP method
            status: Request status
            error_message: Error message if failed
            response_time_ms: Response time in milliseconds
            extra_data: Additional metadata
        
        Returns:
            Log ID if successful, None otherwise
        """
        try:
            session = get_session()
            
            log_entry = RequestLog(
                run_id=run_id,
                question=question,
                answer=answer,
                endpoint=endpoint,
                method=method,
                status=status,
                error_message=error_message,
                response_time_ms=response_time_ms,
                extra_data=extra_data
            )
            
            session.add(log_entry)
            session.commit()
            
            log_id = log_entry.id
            logger.info(f"Logged complete request: run_id={run_id}, log_id={log_id}, status={status}")
            
            return log_id
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to log complete request: {e}")
            session.rollback()
            return None
        finally:
            session.close()
    
    def get_logs(
        self,
        limit: int = 100,
        offset: int = 0,
        status: Optional[str] = None,
        run_id: Optional[str] = None
    ) -> list:
        """
        Retrieve request logs
        
        Args:
            limit: Maximum number of logs to retrieve
            offset: Offset for pagination
            status: Filter by status
            run_id: Filter by run_id
        
        Returns:
            List of RequestLog objects
        """
        try:
            session = get_session()
            
            query = session.query(RequestLog)
            
            if status:
                query = query.filter(RequestLog.status == status)
            if run_id:
                query = query.filter(RequestLog.run_id == run_id)
            
            logs = query.order_by(RequestLog.timestamp.desc()).limit(limit).offset(offset).all()
            
            return logs
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to retrieve logs: {e}")
            return []
        finally:
            session.close()


# Singleton instance
_request_logger = None


def get_request_logger() -> RequestLogger:
    """Get the singleton RequestLogger instance"""
    global _request_logger
    if _request_logger is None:
        _request_logger = RequestLogger()
    return _request_logger
