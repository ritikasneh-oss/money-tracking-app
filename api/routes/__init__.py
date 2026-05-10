"""Routes Module"""
from app.api.routes.health import router as health_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.transactions import router as transactions_router
from app.api.routes.categories import router as categories_router
from app.api.routes.bank_accounts import router as bank_accounts_router
from app.api.routes.gmail_auth import router as gmail_auth_router
from app.api.routes.sync import router as sync_router

__all__ = [
    "health_router",
    "auth_router",
    "users_router",
    "transactions_router",
    "categories_router",
    "bank_accounts_router",
    "gmail_auth_router",
    "sync_router",
]
