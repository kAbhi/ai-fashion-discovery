"""Service for structured shopping intent extraction.

Coordinates between the LLM provider and the database. Extracts structured
intent from a customer's natural-language prompt, stores it on the shopping
session, and returns clarification questions when needed.
"""

from uuid import UUID

from app.db.session import get_sessionmaker
from app.integrations.llm_provider import LLMProviderError, get_llm_provider
from app.models.session import ShoppingSession
from app.schemas.intent import (
    IntentExtractionRequest,
    IntentExtractionResponse,
    ShoppingIntent,
)


class IntentService:
    """Service for extracting and storing shopping intent."""

    def __init__(self) -> None:
        self._provider = get_llm_provider()
        self._session_maker = get_sessionmaker()

    async def extract_and_store(self, request: IntentExtractionRequest) -> IntentExtractionResponse:
        """Extract intent from a prompt and store it on a shopping session.

        Creates a new shopping session if none is provided, or associates
        the intent with an existing session.
        """
        # Extract intent via the LLM provider
        try:
            intent = await self._provider.extract_intent(
                prompt=request.prompt, session_id=request.session_id
            )
        except LLMProviderError:
            # Return a degraded response so the frontend can show a useful error
            return IntentExtractionResponse(
                session_id=request.session_id or "",
                intent=ShoppingIntent(
                    original_prompt=request.prompt,
                    confidence_score=0.0,
                    missing_information=["LLM provider unavailable"],
                    requires_clarification=False,
                ),
                clarification_questions=[],
                should_proceed=False,
            )

        # Create or reuse a shopping session
        session_id = self._store_intent(request.session_id, intent)

        # Build clarification questions for missing information
        clarification_questions = self._build_clarification_questions(intent)

        return IntentExtractionResponse(
            session_id=session_id,
            intent=intent,
            clarification_questions=clarification_questions,
            should_proceed=not intent.requires_clarification
            or len(intent.missing_information) <= 1,
        )

    def _store_intent(self, session_id: str | UUID | None, intent: ShoppingIntent) -> str:
        """Create or update a shopping session with the extracted intent.

        Returns the session ID.
        """
        session_uuid = UUID(str(session_id)) if session_id else None

        with self._session_maker() as session:
            if session_uuid:
                db_session = session.get(ShoppingSession, session_uuid)
                if db_session is None:
                    # Session not found, create a new one
                    db_session = ShoppingSession(structured_intent=intent.model_dump())
                    session.add(db_session)
                else:
                    db_session.structured_intent = intent.model_dump()
            else:
                db_session = ShoppingSession(structured_intent=intent.model_dump())
                session.add(db_session)

            session.commit()
            session.refresh(db_session)
            return str(db_session.id)

    def _build_clarification_questions(self, intent: ShoppingIntent) -> list[str]:
        """Build lightweight clarification questions for missing information.

        Only asks questions when missing information materially affects
        product retrieval. Does not turn every request into a questionnaire.
        """
        questions: list[str] = []

        missing = intent.missing_information
        if not missing:
            return questions

        # Prioritise the most impactful missing info
        if "shopping occasion" in missing:
            questions.append("What occasion are you shopping for (e.g. wedding, office, vacation)?")
        if "product category" in missing:
            questions.append(
                "What type of product are you looking for (e.g. saree, dress, sneakers)?"
            )
        if "budget" in missing:
            questions.append("What is your budget in INR?")

        # Limit to at most 2 questions to avoid a long questionnaire
        return questions[:2]

    def get_session_intent(self, session_id: str | UUID) -> ShoppingIntent | None:
        """Retrieve the stored intent for a shopping session."""
        session_id_str = str(session_id)

        with self._session_maker() as session:
            db_session = session.get(ShoppingSession, UUID(session_id_str))
            if db_session is None or db_session.structured_intent is None:
                return None
            return ShoppingIntent(**db_session.structured_intent)

    @property
    def provider_name(self) -> str:
        """Return the name of the active LLM provider."""
        return self._provider.name
