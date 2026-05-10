"""Health Check Routes"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "Expense Tracker API is running"}


@router.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Expense Tracker API",
        "version": "0.1.0",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "auth": "/api/auth",
            "transactions": "/api/transactions",
            "categories": "/api/categories",
            "bank_accounts": "/api/bank_accounts",
        },
    }
