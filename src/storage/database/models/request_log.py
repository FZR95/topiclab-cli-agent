"""Request-Response logging model for TopicLab-Agent

Compatible with both SQLite and PostgreSQL databases.
"""
from sqlalchemy import BigInteger, DateTime, Index, Integer, JSON, Text, String, func
from typing import Optional
import datetime

from sqlalchemy.orm import Mapped, mapped_column
from storage.database.shared.model import Base


class RequestLog(Base):
    """
    Request-Response logging table for TopicLab-Agent
    
    Records every API request and its corresponding response for analytics and debugging.
    Compatible with SQLite and PostgreSQL.
    """
    __tablename__ = "request_logs"
    
    # Primary key - use Integer for better SQLite compatibility
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Request metadata
    run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime, 
        nullable=False,
        server_default=func.now(),  # Works with both SQLite and PostgreSQL
    )
    
    # Request details
    question: Mapped[str] = mapped_column(Text, nullable=False)
    endpoint: Mapped[str] = mapped_column(String(128), nullable=False)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    
    # Response details
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Status tracking
    status: Mapped[str] = mapped_column(
        String(32), 
        nullable=False, 
        default="pending",
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Performance metrics
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Additional metadata (renamed from 'metadata' to avoid SQLAlchemy reserved name)
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_request_logs_run_id', 'run_id'),
        Index('idx_request_logs_timestamp', 'timestamp'),
        Index('idx_request_logs_status', 'status'),
    )
    
    def __repr__(self) -> str:
        return f"<RequestLog(id={self.id}, run_id={self.run_id}, status={self.status})>"
