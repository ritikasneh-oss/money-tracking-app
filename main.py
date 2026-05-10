"""Main FastAPI Application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
from app.config import settings
from app.database import create_tables, engine, Base
from app.api.routes import (
    health_router,
    auth_router,
    users_router,
    transactions_router,
    categories_router,
    bank_accounts_router,
    gmail_auth_router,
    sync_router,
)
from app.models import User, BankAccount, Transaction, Category, RawEmail


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    # Startup: Create database tables
    print("🚀 Starting Expense Tracker API...")
    create_tables()
    print("✅ Database tables created/verified")
    yield
    # Shutdown
    print("🛑 Shutting down Expense Tracker API...")


# Create FastAPI app
app = FastAPI(
    title="Expense Tracker API",
    description="Track expenses from multiple bank accounts with AI-powered categorization",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "localhost:8000"],
)


# Include routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(transactions_router)
app.include_router(categories_router)
app.include_router(bank_accounts_router)
app.include_router(gmail_auth_router)  # Phase 2: Gmail Integration
app.include_router(sync_router)  # Phase 2: Email Sync


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
