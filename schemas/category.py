"""Category Schemas"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    color: str = Field(default="#3b82f6")
    icon: Optional[str] = None
    budget_limit: Optional[float] = None
    budget_period: str = "monthly"


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    budget_limit: Optional[float] = None
    budget_period: Optional[str] = None


class CategoryResponse(CategoryBase):
    id: int
    user_id: int
    is_system: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
