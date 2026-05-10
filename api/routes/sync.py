"""Email synchronization routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models import User
from app.utils.dependencies import get_current_user
from app.services.gmail_service import GmailService
from app.services.transaction_extractor import TransactionExtractor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sync", tags=["Sync"])


@router.post("/gmail")
async def sync_gmail(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Manually trigger Gmail sync for current user.
    
    Fetches new emails and creates transactions.
    """
    try:
        # Check if Gmail is connected
        if not current_user.gmail_connected:
            raise HTTPException(
                status_code=400,
                detail="Gmail account not connected. Please connect first."
            )

        # Initialize Gmail service
        gmail_service = GmailService(db, current_user)
        if not gmail_service.is_connected():
            raise HTTPException(
                status_code=400,
                detail="Failed to authenticate with Gmail"
            )

        # Fetch emails
        emails = gmail_service.get_new_emails(max_results=20)
        if emails is None:
            raise HTTPException(
                status_code=500,
                detail="Failed to fetch emails from Gmail"
            )

        if not emails:
            return {
                "status": "success",
                "message": "No new emails found",
                "emails_processed": 0,
                "transactions_created": 0
            }

        # Process emails
        extractor = TransactionExtractor(db, current_user)
        stats = extractor.process_emails_batch(emails)

        # Update user's last sync time
        current_user.updated_at = datetime.utcnow()
        db.add(current_user)
        db.commit()

        logger.info(f"Sync completed for user {current_user.id}: {stats}")

        return {
            "status": "success",
            "message": f"Sync completed: {stats['success']} transactions created",
            "emails_processed": stats['total'],
            "transactions_created": stats['success'],
            "failed": stats['failed'],
            "transaction_ids": stats['transactions']
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Sync failed for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=500,
            detail="Sync process failed. Please try again."
        )


@router.get("/status")
async def sync_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get sync status for current user.
    
    Returns:
        Current sync status and last sync time
    """
    try:
        from sqlalchemy import func
        from app.models import Transaction, RawEmail

        # Count transactions created from emails
        transaction_count = db.query(func.count(Transaction.id)).filter(
            Transaction.user_id == current_user.id
        ).scalar()

        # Get last sync time
        last_sync = current_user.updated_at

        # Count pending emails
        pending_emails = db.query(func.count(RawEmail.id)).filter(
            RawEmail.user_id == current_user.id,
            RawEmail.processing_status == 'pending'
        ).scalar()

        return {
            "gmail_connected": current_user.gmail_connected,
            "last_sync": last_sync,
            "total_transactions": transaction_count,
            "pending_emails": pending_emails,
            "status": "connected" if current_user.gmail_connected else "disconnected"
        }

    except Exception as e:
        logger.error(f"Failed to get sync status: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to get sync status"
        )


@router.get("/history")
async def sync_history(
    skip: int = 0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get sync history for current user.
    
    Returns:
        List of recent syncs with details
    """
    try:
        from app.models import RawEmail

        # Get processed emails
        raw_emails = db.query(RawEmail).filter(
            RawEmail.user_id == current_user.id,
            RawEmail.is_processed == True
        ).order_by(RawEmail.processed_at.desc()).offset(skip).limit(limit).all()

        # Get total count
        total = db.query(RawEmail).filter(
            RawEmail.user_id == current_user.id,
            RawEmail.is_processed == True
        ).count()

        # Format results
        items = [
            {
                "email_id": email.id,
                "subject": email.subject,
                "sender": email.sender,
                "received_at": email.received_at,
                "processed_at": email.processed_at,
                "status": email.processing_status,
                "extraction_error": email.extraction_error
            }
            for email in raw_emails
        ]

        return {
            "items": items,
            "total": total,
            "skip": skip,
            "limit": limit
        }

    except Exception as e:
        logger.error(f"Failed to get sync history: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to get sync history"
        )
