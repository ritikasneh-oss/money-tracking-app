"""Application Constants"""

# Default system categories
DEFAULT_CATEGORIES = [
    {"name": "Groceries", "color": "#10b981", "icon": "🛒"},
    {"name": "Restaurants", "color": "#f59e0b", "icon": "🍽️"},
    {"name": "Transportation", "color": "#06b6d4", "icon": "🚗"},
    {"name": "Shopping", "color": "#ec4899", "icon": "🛍️"},
    {"name": "Entertainment", "color": "#8b5cf6", "icon": "🎬"},
    {"name": "Utilities", "color": "#6366f1", "icon": "💡"},
    {"name": "Healthcare", "color": "#ef4444", "icon": "🏥"},
    {"name": "Education", "color": "#3b82f6", "icon": "📚"},
    {"name": "Travel", "color": "#14b8a6", "icon": "✈️"},
    {"name": "Other", "color": "#6b7280", "icon": "📌"},
]

# Email parsing constants
BANK_KEYWORDS = [
    "transaction",
    "payment",
    "charge",
    "debit",
    "credit",
    "balance",
    "account",
    "transfer",
    "withdrawal",
    "deposit",
]

# Transaction categorization prompt template
TRANSACTION_CATEGORIZATION_PROMPT = """
Given the following transaction details, categorize it into one of these categories:
{categories}

Transaction Details:
- Description: {description}
- Merchant: {merchant}
- Amount: {amount}
- Type: {type}

Respond with ONLY the category name from the list above and your confidence level (0-100).
Format: CATEGORY | CONFIDENCE
"""

# Email sync configuration
EMAIL_SYNC_DEFAULTS = {
    "interval": 3600,  # 1 hour
    "max_emails": 100,
    "retry_attempts": 3,
    "retry_delay": 300,  # 5 minutes
}

# Pagination defaults
PAGINATION_DEFAULTS = {
    "page_size": 20,
    "max_page_size": 100,
}
