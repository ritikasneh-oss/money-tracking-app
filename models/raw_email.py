"""Raw Email Model for storing original email data"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class RawEmail(Base):
    """Store raw email data from Gmail"""
    __tablename__ = "raw_emails"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Gmail message details
    gmail_message_id = Column(String, nullable=False, unique=True, index=True)
    gmail_thread_id = Column(String, nullable=True)
    
    # Email content
    subject = Column(String, nullable=True)
    sender = Column(String, nullable=True, index=True)
    recipients = Column(String, nullable=True)
    
    # Email body
    body_plain = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)
    
    # Metadata
    received_at = Column(DateTime, nullable=True)
    email_labels = Column(String, nullable=True)
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    processing_status = Column(String, nullable=True)
    extraction_status = Column(String, nullable=True)  # success, failed, pending
    extraction_error = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="raw_emails")

    def __repr__(self):
        return f"<RawEmail {self.subject}>"
