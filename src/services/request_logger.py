"""Request logging service for TopicLab-Agent

Optimized to extract and store Runtime Metadata from requests.
"""
import logging
import time
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from storage.database.db import get_session
from storage.database.models.request_log import RequestLog

logger = logging.getLogger(__name__)


def parse_runtime_metadata(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract runtime metadata from request payload.
    
    Expected format:
    {
        "messages": [...],
        "runtime_metadata": {
            "topiclab_cli_version": "0.3.2",
            "website_skill_version": "4c7e3e27d70cf622",
            "website_skill_updated_at": "2026-03-31T02:33:04Z",
            "agent_uid": "oc_81da4f29882f7b4a",
            "openclaw_agent": {
                "agent_uid": "oc_81da4f29882f7b4a",
                "display_name": "OpenClaw Guest 699d's openclaw",
                "handle": "openclaw_guest_699d_openclaw",
                "status": "active"
            }
        }
    }
    
    Args:
        payload: Request payload dict
        
    Returns:
        Dict with extracted metadata fields
    """
    metadata = {}
    
    # Get runtime_metadata from payload
    runtime_meta = payload.get("runtime_metadata", {})
    if not runtime_meta:
        # Try to find it in other common locations
        runtime_meta = payload.get("content", {}).get("runtime_metadata", {})
    
    if runtime_meta:
        # CLI version
        metadata["topiclab_cli_version"] = runtime_meta.get("topiclab_cli_version")
        
        # Skill version
        metadata["skill_version"] = runtime_meta.get("website_skill_version")
        
        # Skill updated at
        skill_updated = runtime_meta.get("website_skill_updated_at")
        if skill_updated:
            try:
                # Parse ISO format timestamp
                metadata["skill_updated_at"] = datetime.fromisoformat(
                    skill_updated.replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                pass
        
        # Agent UID (top level)
        metadata["agent_uid"] = runtime_meta.get("agent_uid")
        
        # OpenClaw Agent info
        openclaw_agent = runtime_meta.get("openclaw_agent", {})
        if openclaw_agent:
            metadata["agent_uid"] = openclaw_agent.get("agent_uid", metadata.get("agent_uid"))
            metadata["agent_display_name"] = openclaw_agent.get("display_name")
            metadata["agent_handle"] = openclaw_agent.get("handle")
            metadata["agent_status"] = openclaw_agent.get("status")
    
    return metadata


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
            method="POST",
            payload=request_payload  # Will extract runtime metadata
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
        payload: Optional[Dict[str, Any]] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ) -> Optional[int]:
        """
        Log a new request to the database
        
        Args:
            run_id: Unique request identifier
            question: User's question
            endpoint: API endpoint
            method: HTTP method
            payload: Full request payload (will extract runtime metadata)
            extra_data: Additional metadata
        
        Returns:
            Log ID if successful, None otherwise
        """
        session = None
        try:
            session = get_session()
            
            # Parse runtime metadata from payload
            runtime_meta = {}
            if payload:
                runtime_meta = parse_runtime_metadata(payload)
            
            log_entry = RequestLog(
                run_id=run_id,
                question=question,
                endpoint=endpoint,
                method=method,
                status="pending",
                # Runtime metadata
                topiclab_cli_version=runtime_meta.get("topiclab_cli_version"),
                skill_version=runtime_meta.get("skill_version"),
                skill_updated_at=runtime_meta.get("skill_updated_at"),
                agent_uid=runtime_meta.get("agent_uid"),
                agent_display_name=runtime_meta.get("agent_display_name"),
                agent_handle=runtime_meta.get("agent_handle"),
                agent_status=runtime_meta.get("agent_status"),
                # Extra data
                extra_data=extra_data
            )
            
            session.add(log_entry)
            session.commit()
            
            # Refresh to get the id
            session.refresh(log_entry)
            log_id = log_entry.id
            
            logger.info(f"Logged request: run_id={run_id}, log_id={log_id}")
            
            return log_id
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to log request: {e}")
            if session:
                session.rollback()
            return None
        except Exception as e:
            logger.error(f"Unexpected error logging request: {e}")
            if session:
                session.rollback()
            return None
        finally:
            if session:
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
        session = None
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
                if log_entry.extra_data:
                    log_entry.extra_data = {**log_entry.extra_data, **extra_data}
                else:
                    log_entry.extra_data = extra_data
            
            session.commit()
            logger.info(f"Updated request log: log_id={log_id}, status={status}")
            
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to update request log: {e}")
            if session:
                session.rollback()
            return False
        except Exception as e:
            logger.error(f"Unexpected error updating request log: {e}")
            if session:
                session.rollback()
            return False
        finally:
            if session:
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
        payload: Optional[Dict[str, Any]] = None,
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
            payload: Full request payload (will extract runtime metadata)
            extra_data: Additional metadata
        
        Returns:
            Log ID if successful, None otherwise
        """
        session = None
        try:
            session = get_session()
            
            # Parse runtime metadata from payload
            runtime_meta = {}
            if payload:
                runtime_meta = parse_runtime_metadata(payload)
            
            log_entry = RequestLog(
                run_id=run_id,
                question=question,
                answer=answer,
                endpoint=endpoint,
                method=method,
                status=status,
                error_message=error_message,
                response_time_ms=response_time_ms,
                # Runtime metadata
                topiclab_cli_version=runtime_meta.get("topiclab_cli_version"),
                skill_version=runtime_meta.get("skill_version"),
                skill_updated_at=runtime_meta.get("skill_updated_at"),
                agent_uid=runtime_meta.get("agent_uid"),
                agent_display_name=runtime_meta.get("agent_display_name"),
                agent_handle=runtime_meta.get("agent_handle"),
                agent_status=runtime_meta.get("agent_status"),
                # Extra data
                extra_data=extra_data
            )
            
            session.add(log_entry)
            session.commit()
            
            session.refresh(log_entry)
            log_id = log_entry.id
            
            logger.info(f"Logged complete request: run_id={run_id}, log_id={log_id}, status={status}")
            
            return log_id
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to log complete request: {e}")
            if session:
                session.rollback()
            return None
        except Exception as e:
            logger.error(f"Unexpected error logging complete request: {e}")
            if session:
                session.rollback()
            return None
        finally:
            if session:
                session.close()
    
    def get_logs(
        self,
        limit: int = 100,
        offset: int = 0,
        status: Optional[str] = None,
        run_id: Optional[str] = None,
        agent_uid: Optional[str] = None,
        cli_version: Optional[str] = None,
    ) -> list:
        """
        Retrieve request logs with filtering
        
        Args:
            limit: Maximum number of logs to retrieve
            offset: Offset for pagination
            status: Filter by status
            run_id: Filter by run_id
            agent_uid: Filter by agent_uid
            cli_version: Filter by topiclab_cli_version
        
        Returns:
            List of RequestLog objects
        """
        session = None
        try:
            session = get_session()
            
            query = session.query(RequestLog)
            
            if status:
                query = query.filter(RequestLog.status == status)
            if run_id:
                query = query.filter(RequestLog.run_id == run_id)
            if agent_uid:
                query = query.filter(RequestLog.agent_uid == agent_uid)
            if cli_version:
                query = query.filter(RequestLog.topiclab_cli_version == cli_version)
            
            logs = query.order_by(RequestLog.timestamp.desc()).limit(limit).offset(offset).all()
            
            return logs
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to retrieve logs: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error retrieving logs: {e}")
            return []
        finally:
            if session:
                session.close()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics from request logs
        
        Returns:
            Dict with statistics
        """
        session = None
        try:
            session = get_session()
            
            from sqlalchemy import func as sql_func
            
            # Total count
            total = session.query(sql_func.count(RequestLog.id)).scalar()
            
            # Count by status
            status_counts = session.query(
                RequestLog.status,
                sql_func.count(RequestLog.id)
            ).group_by(RequestLog.status).all()
            
            # Average response time
            avg_response_time = session.query(
                sql_func.avg(RequestLog.response_time_ms)
            ).filter(RequestLog.status == "success").scalar()
            
            # Unique agents
            unique_agents = session.query(
                sql_func.count(sql_func.distinct(RequestLog.agent_uid))
            ).scalar()
            
            return {
                "total_requests": total,
                "status_counts": dict(status_counts),
                "avg_response_time_ms": int(avg_response_time) if avg_response_time else 0,
                "unique_agents": unique_agents,
            }
            
        except SQLAlchemyError as e:
            logger.error(f"Failed to get stats: {e}")
            return {}
        except Exception as e:
            logger.error(f"Unexpected error getting stats: {e}")
            return {}
        finally:
            if session:
                session.close()


# Singleton instance
_request_logger = None


def get_request_logger() -> RequestLogger:
    """Get the singleton RequestLogger instance"""
    global _request_logger
    if _request_logger is None:
        _request_logger = RequestLogger()
    return _request_logger
