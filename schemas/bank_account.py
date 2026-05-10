"""Bank Account Schemas"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.models.bank_account import AccountType


class BankAccountBase(BaseModel):
    bank_name: str = Field(..., min_length=1, max_length=100)
    account_name: str = Field(..., min_length=1, max_length=100)
    account_number: Optional[str] = None
    account_type: AccountType = AccountType.CHECKING
    currency: str = "USD"
    account_holder: Optional[str] = None


class BankAccountCreate(BankAccountBase):
    pass


class BankAccountUpdate(BaseModel):
    account_name: Optional[str] = None
    account_type: Optional[AccountType] = None
    currency: Optional[str] = None
    account_holder: Optional[str] = None
    is_active: Optional[bool] = None


class BankAccountResponse(BankAccountBase):
    id: int
    user_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_synced: Optional[datetime]

    class Config:
        from_attributes = True
