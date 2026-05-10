"""API Routes"""
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.transactions import router as transactions_router
from app.api.routes.categories import router as categories_router
from app.api.routes.bank_accounts import router as bank_accounts_router
from app.api.routes.health import router as health_router

__all__ = [
    "auth_router",
    "users_router",
    "transactions_router",
    "categories_router",
    "bank_accounts_router",
    "health_router",
]
