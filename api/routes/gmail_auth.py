"""Gmail authentication and connection routes."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.utils.dependencies import get_current_user
from app.services.gmail_service import GmailService, GmailOAuth2Flow
from app.schemas import UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth/gmail", tags=["Gmail"])


@router.post("/connect")
async def connect_gmail(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get Gmail authorization URL.
    
    User should visit the returned URL to authorize the app.
    
    Returns:
        Authorization URL for Gmail OAuth2
    """
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from app.config import settings

        # Create OAuth2 flow
        flow = InstalledAppFlow.from_client_config(
            {
                'installed': {
                    'client_id': settings.GMAIL_CLIENT_ID,
                    'client_secret': settings.GMAIL_CLIENT_SECRET,
                    'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                    'token_uri': 'https://oauth2.googleapis.com/token',
                    'redirect_uris': [f"{settings.APP_URL}/api/auth/gmail/callback"],
                }
            },
            scopes=['https://www.googleapis.com/auth/gmail.readonly']
        )

        # Generate auth URL
        auth_url, state = flow.authorization_url(prompt='consent')

        # Store state in session for verification
        return {
            "auth_url": auth_url,
            "message": "Visit this URL to authorize Gmail access",
            "instruction": "You will be redirected back to the app after authorization"
        }

    except Exception as e:
        logger.error(f"Failed to get Gmail auth URL: {e}")
        raise HTTPException(status_code=500, detail="Failed to initiate Gmail authorization")


@router.get("/callback")
async def gmail_callback(
    code: str,
    state: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Handle Gmail OAuth2 callback.
    
    Called after user authorizes the app on Google's OAuth2 screen.
    """
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from app.config import settings

        # Exchange code for tokens
        from google_auth_oauthlib.flow import InstalledAppFlow

        flow = InstalledAppFlow.from_client_config(
            {
                'installed': {
                    'client_id': settings.GMAIL_CLIENT_ID,
                    'client_secret': settings.GMAIL_CLIENT_SECRET,
                    'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
                    'token_uri': 'https://oauth2.googleapis.com/token',
                    'redirect_uris': [f"{settings.APP_URL}/api/auth/gmail/callback"],
                }
            },
            scopes=['https://www.googleapis.com/auth/gmail.readonly']
        )

        # Get credentials from authorization code
        credentials = flow.fetch_token(code=code)

        # Store tokens in user
        current_user.gmail_access_token = credentials.get('access_token')
        current_user.gmail_refresh_token = credentials.get('refresh_token')
        current_user.gmail_connected = True

        if 'expiry' in credentials:
            from datetime import datetime
            current_user.gmail_token_expiry = datetime.fromisoformat(credentials['expiry'])

        db.add(current_user)
        db.commit()

        logger.info(f"Successfully connected Gmail for user {current_user.id}")

        return {
            "status": "success",
            "message": "Gmail account connected successfully",
            "gmail_connected": current_user.gmail_connected
        }

    except Exception as e:
        logger.error(f"Failed to handle Gmail callback: {e}")
        raise HTTPException(status_code=500, detail="Failed to connect Gmail account")


@router.post("/disconnect")
async def disconnect_gmail(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """Disconnect Gmail account."""
    try:
        # Create service and disconnect
        service = GmailService(db, current_user)
        success = service.disconnect()

        if success:
            logger.info(f"Disconnected Gmail for user {current_user.id}")
            return {
                "status": "success",
                "message": "Gmail account disconnected",
                "gmail_connected": False
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to disconnect Gmail")

    except Exception as e:
        logger.error(f"Failed to disconnect Gmail: {e}")
        raise HTTPException(status_code=500, detail="Failed to disconnect Gmail account")


@router.get("/status")
async def gmail_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """Get Gmail connection status."""
    return {
        "gmail_connected": current_user.gmail_connected,
        "last_sync": current_user.updated_at,
        "status": "connected" if current_user.gmail_connected else "disconnected"
    }
