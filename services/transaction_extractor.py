"""Transaction extractor service for creating transactions from emails."""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session
from app.models import User, BankAccount, Transaction, RawEmail, Category
from app.services.email_parser import EmailParser
from app.utils.constants import DEFAULT_CATEGORIES

logger = logging.getLogger(__name__)


class TransactionExtractor:
    """Extract and create transactions from parsed emails."""

    def __init__(self, db: Session, user: User):
        """
        Initialize transaction extractor.
        
        Args:
            db: Database session
            user: User to create transactions for
        """
        self.db = db
        self.user = user

    def process_email(self, email: Dict[str, Any]) -> Optional[Transaction]:
        """
        Process email and create transaction if valid.
        
        Args:
            email: Email dictionary from Gmail
        
        Returns:
            Created Transaction or None
        """
        try:
            # Store raw email first
            raw_email = self._store_raw_email(email)
            if not raw_email:
                logger.error("Failed to store raw email")
                return None

            # Parse email
            parsed_data = EmailParser.parse_email(email)
            if not parsed_data:
                logger.warning(f"Could not parse email {email.get('message_id')}")
                raw_email.processing_status = "parsed_failed"
                self.db.commit()
                return None

            # Find matching bank account
            bank_account = self._find_bank_account(parsed_data['bank_name'])
            if not bank_account:
                logger.warning(f"No bank account found for {parsed_data['bank_name']}")
                raw_email.processing_status = "no_account"
                self.db.commit()
                return None

            # Create transaction
            transaction = self._create_transaction(
                bank_account=bank_account,
                parsed_data=parsed_data,
                raw_email=raw_email,
                email=email
            )

            if transaction:
                raw_email.processing_status = "success"
                raw_email.is_processed = True
                raw_email.processed_at = datetime.utcnow()
                self.db.commit()
                logger.info(f"Successfully created transaction from email {email.get('message_id')}")
                return transaction
            else:
                raw_email.processing_status = "transaction_failed"
                self.db.commit()
                return None

        except Exception as e:
            logger.error(f"Error processing email: {e}")
            return None

    def _store_raw_email(self, email: Dict[str, Any]) -> Optional[RawEmail]:
        """
        Store raw email for audit trail.
        
        Args:
            email: Email dictionary from Gmail
        
        Returns:
            Created RawEmail model or None
        """
        try:
            # Check if email already stored
            existing = self.db.query(RawEmail).filter(
                RawEmail.gmail_message_id == email.get('message_id'),
                RawEmail.user_id == self.user.id
            ).first()

            if existing:
                logger.debug(f"Email {email.get('message_id')} already stored")
                return existing

            # Create new raw email record
            raw_email = RawEmail(
                user_id=self.user.id,
                gmail_message_id=email.get('message_id'),
                gmail_thread_id=email.get('thread_id'),
                subject=email.get('subject', ''),
                sender=email.get('from', ''),
                recipients=email.get('to', ''),
                body_plain=email.get('body_plain', ''),
                body_html=email.get('body_html', ''),
                received_at=email.get('received_at', datetime.utcnow()),
                email_labels=','.join(email.get('labels', [])),
                processing_status='pending'
            )

            self.db.add(raw_email)
            self.db.commit()

            logger.debug(f"Stored raw email {email.get('message_id')}")
            return raw_email

        except Exception as e:
            logger.error(f"Failed to store raw email: {e}")
            return None

    def _find_bank_account(self, bank_name: str) -> Optional[BankAccount]:
        """
        Find bank account matching the bank name.
        
        Args:
            bank_name: Bank name from parsed email
        
        Returns:
            BankAccount or None
        """
        try:
            # Search for matching account
            account = self.db.query(BankAccount).filter(
                BankAccount.user_id == self.user.id,
                BankAccount.bank_name.ilike(f"%{bank_name}%"),
                BankAccount.is_active == True
            ).first()

            if account:
                return account

            # If no exact match, try to find any active account
            # (fallback: user has single account)
            accounts = self.db.query(BankAccount).filter(
                BankAccount.user_id == self.user.id,
                BankAccount.is_active == True
            ).all()

            if len(accounts) == 1:
                logger.warning(f"No exact match for {bank_name}, using only active account")
                return accounts[0]

            logger.warning(f"Could not find matching account for {bank_name}")
            return None

        except Exception as e:
            logger.error(f"Error finding bank account: {e}")
            return None

    def _create_transaction(
        self,
        bank_account: BankAccount,
        parsed_data: Dict[str, Any],
        raw_email: RawEmail,
        email: Dict[str, Any]
    ) -> Optional[Transaction]:
        """
        Create transaction from parsed email data.
        
        Args:
            bank_account: BankAccount for transaction
            parsed_data: Parsed transaction data
            raw_email: RawEmail record
            email: Original email dictionary
        
        Returns:
            Created Transaction or None
        """
        try:
            # Get default category or category by name
            category = self._find_or_create_category(parsed_data.get('merchant', 'Other'))

            # Create transaction
            transaction = Transaction(
                user_id=self.user.id,
                bank_account_id=bank_account.id,
                category_id=category.id if category else None,
                amount=Decimal(str(parsed_data['amount'])),
                currency=bank_account.currency,
                transaction_date=parsed_data.get('transaction_date', datetime.utcnow()),
                posted_date=email.get('received_at', datetime.utcnow()),
                description=parsed_data.get('merchant', 'Transaction from email'),
                merchant=parsed_data.get('merchant', ''),
                transaction_type=parsed_data.get('transaction_type').value,
                status='completed',
                raw_email_id=raw_email.id,
                email_subject=email.get('subject', ''),
                ai_category=None,  # Will be filled by Phase 3 (LLM)
                ai_confidence=0.0
            )

            self.db.add(transaction)
            self.db.commit()

            logger.info(f"Created transaction {transaction.id} from email")
            return transaction

        except Exception as e:
            logger.error(f"Failed to create transaction: {e}")
            return None

    def _find_or_create_category(self, merchant_name: str) -> Optional[Category]:
        """
        Find matching category or create one from merchant name.
        
        Args:
            merchant_name: Merchant name from parsed email
        
        Returns:
            Category or None
        """
        try:
            # Search for existing category with similar name
            category = self.db.query(Category).filter(
                Category.user_id == self.user.id,
                Category.name.ilike(f"%{merchant_name[:3]}%")
            ).first()

            if category:
                return category

            # Try to match to default category by keywords
            for default_cat in DEFAULT_CATEGORIES:
                if any(keyword.lower() in merchant_name.lower() for keyword in default_cat.get('keywords', [])):
                    # Find or create this category
                    category = self.db.query(Category).filter(
                        Category.user_id == self.user.id,
                        Category.name == default_cat['name']
                    ).first()

                    if category:
                        return category

            # Use "Other" category as fallback
            other_category = self.db.query(Category).filter(
                Category.user_id == self.user.id,
                Category.name == 'Other'
            ).first()

            return other_category

        except Exception as e:
            logger.error(f"Error finding category: {e}")
            return None

    def process_emails_batch(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Process multiple emails.
        
        Args:
            emails: List of email dictionaries
        
        Returns:
            Dictionary with processing statistics
        """
        stats = {
            'total': len(emails),
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'transactions': []
        }

        for email in emails:
            try:
                transaction = self.process_email(email)
                if transaction:
                    stats['success'] += 1
                    stats['transactions'].append(transaction.id)
                else:
                    stats['failed'] += 1
            except Exception as e:
                logger.error(f"Error processing email batch: {e}")
                stats['skipped'] += 1

        logger.info(f"Batch processing complete: {stats}")
        return stats


class TransactionValidator:
    """Validate extracted transactions."""

    @staticmethod
    def validate_transaction(transaction_data: Dict[str, Any]) -> bool:
        """
        Validate transaction data.
        
        Args:
            transaction_data: Transaction data dictionary
        
        Returns:
            True if valid, False otherwise
        """
        # Check required fields
        if not all(k in transaction_data for k in ['amount', 'merchant', 'transaction_type']):
            logger.warning("Missing required transaction fields")
            return False

        # Validate amount
        try:
            amount = float(transaction_data['amount'])
            if amount <= 0:
                logger.warning(f"Invalid amount: {amount}")
                return False
        except (ValueError, TypeError):
            logger.warning(f"Amount not numeric: {transaction_data['amount']}")
            return False

        # Validate merchant
        if not transaction_data.get('merchant') or len(str(transaction_data['merchant'])) < 2:
            logger.warning("Invalid merchant name")
            return False

        # Validate type
        if transaction_data.get('transaction_type') not in ['debit', 'credit', 'transfer']:
            logger.warning(f"Invalid transaction type: {transaction_data.get('transaction_type')}")
            return False

        return True

    @staticmethod
    def detect_duplicate(
        db: Session,
        user_id: int,
        bank_account_id: int,
        amount: float,
        merchant: str,
        transaction_date: datetime
    ) -> bool:
        """
        Detect if transaction is likely a duplicate.
        
        Args:
            db: Database session
            user_id: User ID
            bank_account_id: Bank account ID
            amount: Transaction amount
            merchant: Merchant name
            transaction_date: Transaction date
        
        Returns:
            True if duplicate likely, False otherwise
        """
        # Look for exact match within same day
        existing = db.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.bank_account_id == bank_account_id,
            Transaction.amount == Decimal(str(amount)),
            Transaction.merchant.ilike(merchant),
            Transaction.transaction_date >= transaction_date.replace(hour=0, minute=0, second=0),
            Transaction.transaction_date < transaction_date.replace(hour=23, minute=59, second=59)
        ).first()

        return existing is not None
