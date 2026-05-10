"""Gmail service for authenticating and fetching emails from user's Gmail account."""

import os
import base64
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from sqlalchemy.orm import Session
from app.models import User
from app.config import settings

logger = logging.getLogger(__name__)

# Gmail API scopes
GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
GMAIL_API_VERSION = 'v1'


class GmailService:
    """Handle Gmail OAuth2 authentication and email operations."""

    def __init__(self, db: Session, user: User):
        """
        Initialize Gmail service for a specific user.
        
        Args:
            db: Database session
            user: User model with Gmail tokens
        """
        self.db = db
        self.user = user
        self.service = None
        self._authenticate()

    def _authenticate(self) -> bool:
        """
        Authenticate with Gmail using stored refresh token.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.user.gmail_refresh_token:
                logger.error(f"User {self.user.id} has no Gmail refresh token")
                return False

            # Create credentials from stored refresh token
            credentials = Credentials(
                token=self.user.gmail_access_token,
                refresh_token=self.user.gmail_refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=settings.GMAIL_CLIENT_ID,
                client_secret=settings.GMAIL_CLIENT_SECRET,
                scopes=GMAIL_SCOPES
            )

            # Refresh if needed
            if credentials.expired and credentials.refresh_token:
                try:
                    credentials.refresh(Request())
                    # Update user's access token
                    self.user.gmail_access_token = credentials.token
                    self.user.gmail_token_expiry = credentials.expiry
                    self.db.commit()
                    logger.info(f"Refreshed Gmail token for user {self.user.id}")
                except RefreshError as e:
                    logger.error(f"Failed to refresh Gmail token for user {self.user.id}: {e}")
                    return False

            # Build Gmail service
            self.service = build('gmail', GMAIL_API_VERSION, credentials=credentials)
            logger.info(f"Authenticated with Gmail for user {self.user.id}")
            return True

        except Exception as e:
            logger.error(f"Gmail authentication failed for user {self.user.id}: {e}")
            return False

    def get_new_emails(self, since_timestamp: Optional[int] = None, max_results: int = 10) -> Optional[List[Dict[str, Any]]]:
        """
        Fetch new emails from Gmail inbox.
        
        Args:
            since_timestamp: Unix timestamp to fetch emails after
            max_results: Maximum number of emails to fetch
        
        Returns:
            List of email dictionaries or None on error
        """
        if not self.service:
            logger.error(f"Gmail service not authenticated for user {self.user.id}")
            return None

        try:
            # Build query
            query = 'from:notification@* OR from:alerts@* OR from:statements@*'
            
            if since_timestamp:
                # Convert timestamp to RFC3339 format
                since_date = datetime.fromtimestamp(since_timestamp).strftime('%Y/%m/%d')
                query += f' after:{since_date}'

            # Get message list
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results,
                labelIds=['INBOX']
            ).execute()

            messages = results.get('messages', [])
            if not messages:
                logger.info(f"No new emails found for user {self.user.id}")
                return []

            # Fetch full message details
            emails = []
            for message in messages:
                try:
                    email = self._get_message_details(message['id'])
                    if email:
                        emails.append(email)
                except Exception as e:
                    logger.error(f"Failed to fetch message {message['id']}: {e}")
                    continue

            logger.info(f"Fetched {len(emails)} emails for user {self.user.id}")
            return emails

        except HttpError as e:
            logger.error(f"Gmail API error for user {self.user.id}: {e}")
            return None

    def _get_message_details(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Get full details of a single Gmail message.
        
        Args:
            message_id: Gmail message ID
        
        Returns:
            Message dictionary with headers and body
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            headers = message['payload']['headers']
            header_dict = {h['name']: h['value'] for h in headers}

            # Extract body
            body = self._get_message_body(message['payload'])

            return {
                'message_id': message_id,
                'thread_id': message['threadId'],
                'subject': header_dict.get('Subject', ''),
                'from': header_dict.get('From', ''),
                'to': header_dict.get('To', ''),
                'date': header_dict.get('Date', ''),
                'body_plain': body['plain'],
                'body_html': body['html'],
                'labels': message.get('labelIds', []),
                'received_at': datetime.fromisoformat(
                    header_dict.get('Date', datetime.now().isoformat())
                )
            }

        except Exception as e:
            logger.error(f"Failed to get message details for {message_id}: {e}")
            return None

    def _get_message_body(self, payload: Dict[str, Any]) -> Dict[str, str]:
        """
        Extract message body from Gmail payload.
        
        Args:
            payload: Gmail message payload
        
        Returns:
            Dictionary with 'plain' and 'html' body
        """
        body = {'plain': '', 'html': ''}

        if 'parts' in payload:
            # Multipart message
            for part in payload['parts']:
                mime_type = part['mimeType']
                if mime_type == 'text/plain':
                    if 'data' in part['body']:
                        body['plain'] = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8', errors='ignore')
                elif mime_type == 'text/html':
                    if 'data' in part['body']:
                        body['html'] = base64.urlsafe_b64decode(
                            part['body']['data']
                        ).decode('utf-8', errors='ignore')
        else:
            # Simple message
            if 'body' in payload and 'data' in payload['body']:
                data = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors='ignore')
                body['plain'] = data

        return body

    def disconnect(self) -> bool:
        """
        Disconnect Gmail account and clear tokens.
        
        Returns:
            True if successful
        """
        try:
            self.user.gmail_connected = False
            self.user.gmail_access_token = None
            self.user.gmail_refresh_token = None
            self.user.gmail_token_expiry = None
            self.db.commit()
            logger.info(f"Disconnected Gmail for user {self.user.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to disconnect Gmail for user {self.user.id}: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if user has valid Gmail connection."""
        return (
            self.user.gmail_connected and
            self.user.gmail_refresh_token is not None and
            self.service is not None
        )


class GmailOAuth2Flow:
    """Handle Gmail OAuth2 authentication flow."""

    @staticmethod
    def get_authorization_url() -> str:
        """
        Generate Gmail OAuth2 authorization URL.
        
        Returns:
            Authorization URL for user to visit
        """
        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json',  # Download from Google Cloud Console
                GMAIL_SCOPES
            )
            
            # This would normally be handled through FastAPI endpoint
            auth_url, state = flow.authorization_url(
                prompt='consent',
                state=None
            )
            
            return auth_url

        except FileNotFoundError:
            logger.error("credentials.json not found. Download from Google Cloud Console.")
            return ""

    @staticmethod
    def handle_callback(code: str, user: User, db: Session) -> bool:
        """
        Handle OAuth2 callback and store tokens.
        
        Args:
            code: Authorization code from Google
            user: User to store tokens for
            db: Database session
        
        Returns:
            True if successful
        """
        try:
            flow = InstalledAppFlow.from_client_config(
                {
                    'installed': {
                        'client_id': settings.GMAIL_CLIENT_ID,
                        'client_secret': settings.GMAIL_CLIENT_SECRET,
                        'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                        'token_uri': 'https://oauth2.googleapis.com/token',
                        'redirect_uris': [settings.GMAIL_REDIRECT_URI],
                    }
                },
                GMAIL_SCOPES
            )

            # Exchange code for credentials
            credentials = flow.fetch_token(authorization_response=f"http://localhost:8000/api/auth/gmail/callback?code={code}")

            # Store in user
            user.gmail_access_token = credentials['access_token']
            user.gmail_refresh_token = credentials['refresh_token']
            user.gmail_token_expiry = datetime.fromisoformat(
                credentials.get('expiry', datetime.now().isoformat())
            ) if 'expiry' in credentials else None
            user.gmail_connected = True

            db.add(user)
            db.commit()

            logger.info(f"Stored Gmail tokens for user {user.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to handle Gmail OAuth2 callback: {e}")
            return False
