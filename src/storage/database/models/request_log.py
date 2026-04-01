"""Request-Response logging model for TopicLab-Agent"""
from sqlalchemy import BigInteger, DateTime, Index, Integer, JSON, Text, String, text
from typing import Optional
import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from storage.database.shared.model import Base


class RequestLog(Base):
    """
    Request-Response logging table for TopicLab-Agent
    
    Records every API request and its corresponding response for analytics and debugging.
    """
    __tablename__ = "request_logs"
    
    # Primary key
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    
    # Request metadata
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, comment="Unique request identifier")
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
        comment="Request timestamp"
    )
    
    # Request details
    question: Mapped[str] = mapped_column(Text, nullable=False, comment="User's question")
    endpoint: Mapped[str] = mapped_column(String(128), nullable=False, comment="API endpoint called")
    method: Mapped[str] = mapped_column(String(16), nullable=False, comment="HTTP method")
    
    # Response details
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Agent's response")
    
    # Status tracking
    status: Mapped[str] = mapped_column(
        String(32), 
        nullable=False, 
        default="pending",
        comment="Request status: pending, success, error"
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Error message if failed")
    
    # Performance metrics
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, comment="Response time in milliseconds")
    
    # Additional metadata (renamed from 'metadata' to avoid SQLAlchemy reserved name)
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Additional metadata")
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_request_logs_run_id', 'run_id'),
        Index('idx_request_logs_timestamp', 'timestamp'),
        Index('idx_request_logs_status', 'status'),
    )
    
    def __repr__(self) -> str:
        return f"<RequestLog(id={self.id}, run_id={self.run_id}, status={self.status})>"
