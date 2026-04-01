"""Request logging service for TopicLab-Agent

Optimized to extract and store Runtime Metadata from requests.
"""
import logging
import time
import re
import json as json_module
from typing import Optional, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

from storage.database.db import get_session
from storage.database.models.request_log import RequestLog

logger = logging.getLogger(__name__)


def extract_runtime_metadata_from_text(text: str) -> Tuple[str, Dict[str, Any]]:
    """
    Extract runtime metadata from message text.
    
    The runtime metadata is embedded in the text like:
    "如何查看通知 nonce=topiclab-cli-retry-...\n\nRuntime Metadata JSON:\n{...}"
    
    Args:
        text: The message text containing runtime metadata
        
    Returns:
        Tuple of (cleaned_question, metadata_dict)
    """
    metadata = {}
    question = text
    
    if not text:
        return question, metadata
    
    # Find "Runtime Metadata JSON:" marker
    marker = "Runtime Metadata JSON:"
    marker_pos = text.find(marker)
    
    if marker_pos == -1:
        return question, metadata
    
    # Find the JSON object after the marker
    json_start = marker_pos + len(marker)
    while json_start < len(text) and text[json_start] in ' \n\r\t':
        json_start += 1
    
    if json_start >= len(text) or text[json_start] != '{':
        return question, metadata
    
    # Find matching closing brace (handle nested braces)
    brace_count = 0
    json_end = json_start
    for i in range(json_start, len(text)):
        if text[i] == '{':
            brace_count += 1
        elif text[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                json_end = i + 1
                break
    
    if brace_count != 0:
        return question, metadata
    
    # Extract and parse the JSON string
    json_str = text[json_start:json_end]
    
    try:
        runtime_meta = json_module.loads(json_str)
        
        # Extract metadata fields
        metadata["topiclab_cli_version"] = runtime_meta.get("topiclab_cli_version")
        # Skill version field name in runtime metadata
        metadata["skill_version"] = runtime_meta.get("website_skill_version") or runtime_meta.get("skill_version")
        
        # Skill updated at
        skill_updated = runtime_meta.get("website_skill_updated_at")
        if skill_updated:
            try:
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
        
        # Clean the question - remove nonce and Runtime Metadata
        question = text[:marker_pos].strip()
        # Remove nonce if present
        question = re.sub(r'\s*nonce=.*$', '', question).strip()
        
    except (json_module.JSONDecodeError, KeyError) as e:
        logger.warning(f"Failed to parse runtime metadata from text: {e}")
    
    return question, metadata


def parse_runtime_metadata(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract runtime metadata from request payload.
    
    Supports two formats:
    1. Runtime metadata as a separate field:
       {"runtime_metadata": {...}, "messages": [...]}
    
    2. Runtime metadata embedded in message text:
       {"messages": [{"content": "question...Runtime Metadata JSON:\n{...}"}]}
    
    Args:
        payload: Request payload dict
        
    Returns:
        Dict with extracted metadata fields
    """
    metadata = {}
    
    # Try format 1: runtime_metadata as separate field
    runtime_meta = payload.get("runtime_metadata", {})
    if not runtime_meta:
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


def extract_question_and_metadata(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """
    Extract question and runtime metadata from payload.
    
    Handles various payload formats used by different clients:
    - Standard format: {"messages": [...]}
    - CLI format (nested): {"type": "query", "content": {"query": {"prompt": [...]}}}
    
    Args:
        payload: Request payload
        
    Returns:
        Tuple of (question, metadata)
    """
    question = ""
    metadata = {}
    
    # Format A: CLI nested format {"type": "query", "content": {"query": {"prompt": [...]}}}
    if payload.get("type") == "query":
        content = payload.get("content", {})
        query = content.get("query", {})
        prompts = query.get("prompt", [])
        
        for prompt in prompts:
            if prompt.get("type") == "text":
                prompt_content = prompt.get("content", {})
                text = prompt_content.get("text", "")
                
                if text:
                    try:
                        # The text might be a JSON string containing messages
                        inner_payload = json_module.loads(text)
                        if isinstance(inner_payload, dict):
                            messages = inner_payload.get("messages", [])
                            
                            for msg in messages:
                                role = msg.get("role", "")
                                if role == "user" and isinstance(msg.get("content"), list):
                                    for content_item in msg.get("content", []):
                                        if content_item.get("type") == "text":
                                            msg_text = content_item.get("text", "")
                                            if msg_text:
                                                clean_question, extracted_meta = extract_runtime_metadata_from_text(msg_text)
                                                if extracted_meta:
                                                    metadata = extracted_meta
                                                    question = clean_question
                                                else:
                                                    question = msg_text
                                            break
                                    break
                    except (json_module.JSONDecodeError, TypeError):
                        # If text is not JSON, use it directly
                        clean_question, extracted_meta = extract_runtime_metadata_from_text(text)
                        if extracted_meta:
                            metadata = extracted_meta
                            question = clean_question
                        else:
                            question = text
                break
    
    # Format B: Standard format {"messages": [...]}
    if not question:
        messages = payload.get("messages", [])
        
        for msg in messages:
            # Check different message formats
            role = msg.get("role", "")
            msg_type = msg.get("type", "")
            
            # Format B1: {"role": "user", "content": [{"type": "text", "text": "..."}]}
            if role == "user" and isinstance(msg.get("content"), list):
                for content_item in msg.get("content", []):
                    if content_item.get("type") == "text":
                        text = content_item.get("text", "")
                        if text:
                            # Extract metadata from text
                            clean_question, extracted_meta = extract_runtime_metadata_from_text(text)
                            if extracted_meta:
                                metadata = extracted_meta
                                question = clean_question
                            else:
                                question = text
                        break
            
            # Format B2: {"type": "human", "content": "..."}
            elif msg_type == "human" or role == "user":
                content = msg.get("content", "")
                if isinstance(content, str):
                    # Check for embedded metadata
                    clean_question, extracted_meta = extract_runtime_metadata_from_text(content)
                    if extracted_meta:
                        metadata = extracted_meta
                        question = clean_question
                    else:
                        question = content
                break
    
    # If no metadata found in messages, try top-level runtime_metadata
    if not metadata:
        metadata = parse_runtime_metadata(payload)
    
    return question, metadata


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
            question: User's question (can be extracted from payload if empty)
            endpoint: API endpoint
            method: HTTP method
            payload: Full request payload (will extract runtime metadata)
            extra_data: Additional metadata
        
        Returns:
            Log ID if successful, None otherwise
        """
        session = None
        try:
            logger.info(f"log_request called: run_id={run_id}, endpoint={endpoint}")
            session = get_session()
            logger.info(f"Session obtained successfully")
            
            # Extract question and runtime metadata from payload
            runtime_meta = {}
            extracted_question = question
            if payload:
                logger.info(f"Extracting metadata from payload type={type(payload).__name__}")
                extracted_question, runtime_meta = extract_question_and_metadata(payload)
                logger.info(f"Extracted: question={extracted_question}, metadata={runtime_meta}")
                # Use extracted question if original question was empty or just a placeholder
                if not question or question == "如何查看通知":  # Default question
                    question = extracted_question
            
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
