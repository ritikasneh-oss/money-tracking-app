"""Email parser service for extracting transaction data from bank emails."""

import re
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class TransactionType(str, Enum):
    """Transaction type from email."""
    DEBIT = "debit"
    CREDIT = "credit"
    TRANSFER = "transfer"
    UNKNOWN = "unknown"


class BankPattern:
    """Pattern for recognizing bank emails and extracting transaction data."""

    def __init__(self, bank_name: str, keywords: list, patterns: Dict[str, str]):
        """
        Initialize bank pattern.
        
        Args:
            bank_name: Name of the bank
            keywords: Keywords to match bank emails
            patterns: Regex patterns for extracting data
                - amount: Pattern for transaction amount
                - date: Pattern for transaction date
                - merchant: Pattern for merchant name
                - type: Pattern for transaction type
        """
        self.bank_name = bank_name
        self.keywords = keywords
        self.patterns = patterns

    def matches(self, sender: str, subject: str, body: str) -> bool:
        """Check if email matches this bank pattern."""
        text = f"{sender} {subject} {body}".lower()
        return any(keyword.lower() in text for keyword in self.keywords)

    def extract(self, email: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract transaction data from email.
        
        Returns:
            Dictionary with transaction data or None
        """
        text = f"{email['subject']} {email['body_plain']}".lower()
        
        transaction = {
            'bank_name': self.bank_name,
            'merchant': self._extract_field(text, 'merchant'),
            'amount': self._extract_amount(text),
            'transaction_date': self._extract_date(text),
            'transaction_type': self._extract_type(text),
            'raw_text': email['body_plain'],
            'confidence': 0.0
        }
        
        return transaction

    def _extract_field(self, text: str, field_type: str) -> Optional[str]:
        """Extract specific field using regex pattern."""
        if field_type not in self.patterns:
            return None
        
        pattern = self.patterns[field_type]
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            value = match.group(1) if match.groups() else match.group(0)
            return value.strip()
        
        return None

    def _extract_amount(self, text: str) -> Optional[float]:
        """Extract transaction amount."""
        pattern = self.patterns.get('amount')
        if not pattern:
            return None
        
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1) if match.groups() else match.group(0)
            # Clean up amount string
            amount_str = amount_str.replace('$', '').replace(',', '').strip()
            try:
                return float(amount_str)
            except ValueError:
                logger.warning(f"Could not parse amount: {amount_str}")
                return None
        
        return None

    def _extract_date(self, text: str) -> Optional[datetime]:
        """Extract transaction date."""
        pattern = self.patterns.get('date')
        if not pattern:
            return None
        
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(1) if match.groups() else match.group(0)
            try:
                # Try common date formats
                for fmt in ['%m/%d/%Y', '%m/%d/%y', '%Y-%m-%d', '%B %d, %Y', '%b %d, %Y']:
                    try:
                        return datetime.strptime(date_str.strip(), fmt)
                    except ValueError:
                        continue
                
                logger.warning(f"Could not parse date: {date_str}")
                return None
            except Exception as e:
                logger.warning(f"Date parsing error: {e}")
                return None
        
        return None

    def _extract_type(self, text: str) -> TransactionType:
        """Determine if transaction is debit or credit."""
        if any(word in text for word in ['charge', 'debit', 'payment', 'purchase', 'spent']):
            return TransactionType.DEBIT
        elif any(word in text for word in ['credit', 'refund', 'deposit', 'income']):
            return TransactionType.CREDIT
        elif 'transfer' in text:
            return TransactionType.TRANSFER
        
        return TransactionType.UNKNOWN


class EmailParser:
    """Main email parser for extracting transactions from bank emails."""

    # Define patterns for common banks
    BANK_PATTERNS = [
        BankPattern(
            bank_name='Chase',
            keywords=['chase', 'chaseonline'],
            patterns={
                'amount': r'[\$]?([\d,]+\.?\d{0,2})',
                'date': r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})',
                'merchant': r'(?:at|from|to|#)\s+([A-Za-z0-9\s\-\.#]+?)(?:\s+on|\s+was|\s+for|\.|$)',
                'type': r'(debit|credit|charge|payment)'
            }
        ),
        BankPattern(
            bank_name='Bank of America',
            keywords=['bofa', 'bank of america', 'bankofamerica'],
            patterns={
                'amount': r'(?:Amount|amount)[\s:]*[\$]?([\d,]+\.?\d{0,2})',
                'date': r'(?:Date|date)[\s:]*([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})',
                'merchant': r'(?:Merchant|merchant)[\s:]*([A-Za-z0-9\s\-\.]+?)(?:\n|$)',
                'type': r'(?:Type|type|Transaction)[\s:]*([a-z]+)'
            }
        ),
        BankPattern(
            bank_name='Citibank',
            keywords=['citi', 'citibank', 'citicorp'],
            patterns={
                'amount': r'Amount:?\s*[\$]?([\d,]+\.?\d{0,2})',
                'date': r'Date:?\s*([A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})',
                'merchant': r'Merchant:?\s*([A-Za-z0-9\s\-\.]+?)(?:\n|$)',
                'type': r'(?:Purchase|Charge|Debit|Credit|Refund)'
            }
        ),
        BankPattern(
            bank_name='Wells Fargo',
            keywords=['wells fargo', 'wf', 'wellsfargo'],
            patterns={
                'amount': r'Amount:?\s*[\$]?([\d,]+\.?\d{0,2})',
                'date': r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})',
                'merchant': r'(?:Merchant|merchant)[\s:]*([A-Za-z0-9\s\-\.]+?)(?:\n|$)',
                'type': r'(?:debit|credit|charge)'
            }
        ),
        BankPattern(
            bank_name='Capital One',
            keywords=['capital one', 'capitalone', 'cap one'],
            patterns={
                'amount': r'[\$]?([\d,]+\.?\d{0,2})',
                'date': r'([A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})',
                'merchant': r'(?:at|from)\s+([A-Za-z0-9\s\-\.#]+?)(?:\s+on|\n|$)',
                'type': r'(?:charged|purchase)'
            }
        ),
        # Generic fallback pattern for any bank
        BankPattern(
            bank_name='Generic Bank',
            keywords=['charge', 'debit', 'credit', 'transaction', 'payment', 'alert'],
            patterns={
                'amount': r'[\$]?([\d,]+\.?\d{0,2})',
                'date': r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4}|[A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})',
                'merchant': r'(?:at|from|to|merchant)[\s:]*([A-Za-z0-9\s\-\.#,]+?)(?:\n|\s+on|\s+was|$)',
                'type': r'(?:debit|credit|charge|purchase|payment)'
            }
        ),
    ]

    @classmethod
    def parse_email(cls, email: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse email and extract transaction data.
        
        Args:
            email: Email dictionary with subject, body_plain, from fields
        
        Returns:
            Parsed transaction data or None
        """
        if not email.get('body_plain'):
            logger.warning("Email has no plain text body")
            return None

        sender = email.get('from', '').lower()
        subject = email.get('subject', '').lower()
        body = email['body_plain'].lower()

        # Find matching bank pattern
        matching_pattern = None
        for pattern in cls.BANK_PATTERNS:
            if pattern.matches(sender, subject, body):
                matching_pattern = pattern
                break

        if not matching_pattern:
            logger.debug(f"No bank pattern matched for email from {sender}")
            return None

        # Extract data
        try:
            transaction = matching_pattern.extract(email)
            
            # Validate extracted data
            if not cls._is_valid_transaction(transaction):
                logger.debug(f"Invalid transaction data extracted: {transaction}")
                return None

            # Calculate confidence score
            transaction['confidence'] = cls._calculate_confidence(transaction)
            
            logger.info(f"Successfully parsed email from {sender}: {transaction}")
            return transaction

        except Exception as e:
            logger.error(f"Error parsing email from {sender}: {e}")
            return None

    @staticmethod
    def _is_valid_transaction(transaction: Dict[str, Any]) -> bool:
        """Validate extracted transaction data."""
        # Must have amount
        if not transaction.get('amount') or transaction['amount'] <= 0:
            return False
        
        # Should have merchant or description
        if not transaction.get('merchant'):
            return False
        
        # Should have transaction type
        if transaction.get('transaction_type') == TransactionType.UNKNOWN:
            return False
        
        return True

    @staticmethod
    def _calculate_confidence(transaction: Dict[str, Any]) -> float:
        """
        Calculate confidence score for extraction.
        
        Returns:
            Score between 0 and 1
        """
        confidence = 0.0
        
        # Has amount (0.3)
        if transaction.get('amount'):
            confidence += 0.3
        
        # Has merchant (0.3)
        if transaction.get('merchant'):
            confidence += 0.3
        
        # Has date (0.2)
        if transaction.get('transaction_date'):
            confidence += 0.2
        
        # Has transaction type (0.2)
        if transaction.get('transaction_type') != TransactionType.UNKNOWN:
            confidence += 0.2
        
        return min(confidence, 1.0)

    @classmethod
    def extract_text_features(cls, text: str) -> Dict[str, Any]:
        """
        Extract features from email text for fallback parsing.
        
        Args:
            text: Email text content
        
        Returns:
            Dictionary with extracted features
        """
        features = {
            'amounts': cls._find_amounts(text),
            'dates': cls._find_dates(text),
            'email_addresses': cls._find_emails(text),
            'urls': cls._find_urls(text),
        }
        
        return features

    @staticmethod
    def _find_amounts(text: str) -> list:
        """Find all dollar amounts in text."""
        pattern = r'[\$]?([\d,]+\.?\d{0,2})'
        matches = re.findall(pattern, text)
        return [float(m.replace(',', '')) for m in matches if m]

    @staticmethod
    def _find_dates(text: str) -> list:
        """Find all dates in text."""
        patterns = [
            r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})',  # MM/DD/YYYY
            r'([0-9]{4}-[0-9]{1,2}-[0-9]{1,2})',     # YYYY-MM-DD
            r'([A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})', # Month DD, YYYY
        ]
        
        matches = []
        for pattern in patterns:
            matches.extend(re.findall(pattern, text))
        
        return matches

    @staticmethod
    def _find_emails(text: str) -> list:
        """Find all email addresses in text."""
        pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        return re.findall(pattern, text)

    @staticmethod
    def _find_urls(text: str) -> list:
        """Find all URLs in text."""
        pattern = r'https?://[^\s]+'
        return re.findall(pattern, text)
