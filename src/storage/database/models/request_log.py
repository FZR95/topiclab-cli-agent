"""Request-Response logging model for TopicLab-Agent

Optimized to store Runtime Metadata including CLI version, Skill version, and Agent info.
Compatible with both SQLite and PostgreSQL databases.
"""
from sqlalchemy import DateTime, Index, Integer, JSON, Text, String, func
from typing import Optional
import datetime

from sqlalchemy.orm import Mapped, mapped_column
from storage.database.shared.model import Base


class RequestLog(Base):
    """
    Request-Response logging table for TopicLab-Agent
    
    Records every API request with full metadata for analytics and debugging.
    Compatible with SQLite and PostgreSQL.
    """
    __tablename__ = "request_logs"
    
    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Request metadata
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime, 
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    
    # User question and response
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # API endpoint info
    endpoint: Mapped[str] = mapped_column(String(128), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    
    # Status tracking
    status: Mapped[str] = mapped_column(
        String(32), 
        nullable=False, 
        default="pending",
        index=True,
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Performance metrics
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # === Runtime Metadata ===
    # CLI & Skill versions
    topiclab_cli_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    skill_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    skill_updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, nullable=True)
    
    # Agent info
    agent_uid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    agent_display_name: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    agent_handle: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    agent_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    
    # Additional metadata (for future extensibility)
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_request_logs_run_id', 'run_id'),
        Index('idx_request_logs_timestamp', 'timestamp'),
        Index('idx_request_logs_status', 'status'),
        Index('idx_request_logs_agent_uid', 'agent_uid'),
        Index('idx_request_logs_cli_version', 'topiclab_cli_version'),
    )
    
    def __repr__(self) -> str:
        return f"<RequestLog(id={self.id}, run_id={self.run_id}, status={self.status})>"
