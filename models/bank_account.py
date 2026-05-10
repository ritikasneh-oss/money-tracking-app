"""Bank Account Model"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Numeric, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base
import enum


class AccountType(str, enum.Enum):
    """Bank account types"""
    CHECKING = "checking"
    SAVINGS = "savings"
    CREDIT_CARD = "credit_card"
    INVESTMENT = "investment"
    OTHER = "other"


class BankAccount(Base):
    """Bank account model for tracking multiple accounts"""
    __tablename__ = "bank_accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Account details
    bank_name = Column(String, nullable=False, index=True)
    account_name = Column(String, nullable=False)
    account_number = Column(String, nullable=True)  # Last 4 digits or masked
    account_type = Column(Enum(AccountType), default=AccountType.CHECKING)
    currency = Column(String, default="USD")
    
    # Optional fields
    account_holder = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_synced = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="bank_accounts")
    transactions = relationship("Transaction", back_populates="bank_account", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<BankAccount {self.bank_name} - {self.account_name}>"
