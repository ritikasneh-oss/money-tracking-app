"""Transaction Model"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Enum, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
import enum


class TransactionType(str, enum.Enum):
    """Transaction types"""
    DEBIT = "debit"
    CREDIT = "credit"


class TransactionStatus(str, enum.Enum):
    """Transaction status"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Transaction(Base):
    """Transaction model for tracking expenses"""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bank_account_id = Column(Integer, ForeignKey("bank_accounts.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    
    # Transaction details
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String, default="USD")
    transaction_date = Column(DateTime, nullable=False, index=True)
    posted_date = Column(DateTime, nullable=True)
    
    # Transaction description
    description = Column(String, nullable=False, index=True)
    merchant = Column(String, nullable=True, index=True)
    reference_number = Column(String, nullable=True, unique=True)
    
    # Transaction classification
    transaction_type = Column(Enum(TransactionType), default=TransactionType.DEBIT)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.COMPLETED)
    
    # AI Categorization
    ai_category = Column(String, nullable=True)
    ai_confidence = Column(Numeric(3, 2), nullable=True)
    manual_override = Column(Boolean, default=False)
    
    # Email details
    raw_email_id = Column(Integer, ForeignKey("raw_emails.id"), nullable=True)
    email_subject = Column(String, nullable=True)
    
    # Notes and tags
    notes = Column(Text, nullable=True)
    is_recurring = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="transactions")
    bank_account = relationship("BankAccount", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction {self.merchant} - {self.amount}>"
