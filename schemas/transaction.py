"""Transaction Schemas"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.models.transaction import TransactionType, TransactionStatus


class TransactionBase(BaseModel):
    amount: float = Field(..., gt=0)
    currency: str = "USD"
    description: str = Field(..., min_length=1, max_length=500)
    merchant: Optional[str] = None
    transaction_date: datetime
    transaction_type: TransactionType = TransactionType.DEBIT
    notes: Optional[str] = None


class TransactionCreate(TransactionBase):
    bank_account_id: int
    category_id: Optional[int] = None


class TransactionUpdate(BaseModel):
    description: Optional[str] = None
    merchant: Optional[str] = None
    category_id: Optional[int] = None
    notes: Optional[str] = None
    amount: Optional[float] = None
    transaction_date: Optional[datetime] = None


class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    bank_account_id: int
    category_id: Optional[int]
    status: TransactionStatus
    ai_category: Optional[str]
    ai_confidence: Optional[float]
    manual_override: bool
    is_recurring: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransactionDetailResponse(TransactionResponse):
    reference_number: Optional[str]
    posted_date: Optional[datetime]
    email_subject: Optional[str]
