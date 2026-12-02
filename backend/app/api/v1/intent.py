"""Intent extraction REST endpoints.

Thin route handlers: all logic lives in the service layer.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.intent import (
    IntentExtractionRequest,
    IntentExtractionResponse,
)
from app.services.intent_service import IntentService

router = APIRouter(tags=["intent"])


def get_intent_service() -> IntentService:
    return IntentService()


@router.post(
    "/intent/extract",
    response_model=IntentExtractionResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract structured shopping intent from a natural-language prompt",
)
async def extract_intent(
    request: IntentExtractionRequest,
    service: Annotated[IntentService, Depends(get_intent_service)],
) -> IntentExtractionResponse:
    """Extract structured intent from a customer's shopping prompt.

    Returns the structured intent, clarification questions (if any), and
    the shopping session ID for subsequent product search.
    """
    try:
        return await service.extract_and_store(request)
    except Exception as exc:
        # Never leak internal error details to the client
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to extract shopping intent",
        ) from exc


@router.get(
    "/intent/sessions/{session_id}",
    response_model=IntentExtractionResponse,
    summary="Retrieve stored intent for a shopping session",
)
def get_session_intent(
    session_id: UUID,
    service: Annotated[IntentService, Depends(get_intent_service)],
) -> IntentExtractionResponse:
    """Retrieve the previously stored intent for a shopping session."""
    intent = service.get_session_intent(session_id)
    if intent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shopping session not found or has no intent",
        )
    return IntentExtractionResponse(
        session_id=str(session_id),
        intent=intent,
        clarification_questions=[],
        should_proceed=True,
    )
