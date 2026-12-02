"""Tests for the shopping intent extraction service."""

import pytest

from app.schemas.intent import IntentExtractionRequest, ShoppingIntent
from app.services.intent_service import IntentService


class _MockProvider:
    """Mock LLM provider for testing."""

    def __init__(self, intent: ShoppingIntent, should_fail: bool = False):
        self._intent = intent
        self._should_fail = should_fail
        self.name = "mock_test"

    async def extract_intent(self, prompt: str, session_id: str = None) -> ShoppingIntent:
        if self._should_fail:
            from app.integrations.llm_provider import LLMProviderError

            raise LLMProviderError("Provider unavailable")
        return self._intent


@pytest.fixture
def sample_intent() -> ShoppingIntent:
    return ShoppingIntent(
        original_prompt="I need something elegant for my friend's wedding.",
        occasion="wedding",
        product_categories=["saree", "outfit"],
        intended_usage="wedding guest",
        budget=None,
        preferred_styles=["elegant"],
        preferred_colours=[],
        preferred_brands=[],
        explicit_exclusions=["flashy"],
        inferred_preferences=[],
        confidence_score=0.8,
        missing_information=["budget"],
        requires_clarification=False,
    )


@pytest.mark.asyncio
async def test_extract_and_store_creates_session(sample_intent: ShoppingIntent) -> None:
    """Intent extraction creates a shopping session and stores the intent."""
    provider = _MockProvider(sample_intent)
    service = IntentService()
    service._provider = provider  # type: ignore[assignment]

    request = IntentExtractionRequest(prompt="I need something elegant for my friend's wedding.")
    response = await service.extract_and_store(request)

    assert response.session_id
    assert response.intent.original_prompt == sample_intent.original_prompt
    assert response.intent.occasion == "wedding"
    assert response.intent.product_categories == ["saree", "outfit"]
    assert response.intent.explicit_exclusions == ["flashy"]
    assert response.should_proceed is True


@pytest.mark.asyncio
async def test_extract_and_store_llm_failure() -> None:
    """When the LLM provider fails, return a degraded response without crashing."""
    provider = _MockProvider(ShoppingIntent(original_prompt="test"), should_fail=True)
    service = IntentService()
    service._provider = provider  # type: ignore[assignment]

    request = IntentExtractionRequest(prompt="I need something elegant.")
    response = await service.extract_and_store(request)

    assert response.intent.confidence_score == 0.0
    assert response.should_proceed is False
    assert "LLM provider unavailable" in response.intent.missing_information


@pytest.mark.asyncio
async def test_clarification_questions_for_missing_info(sample_intent: ShoppingIntent) -> None:
    """Clarification questions are built for missing information."""
    provider = _MockProvider(sample_intent)
    service = IntentService()
    service._provider = provider  # type: ignore[assignment]

    # sample_intent has missing_information=["budget"], requires_clarification=False
    request = IntentExtractionRequest(prompt="test")
    response = await service.extract_and_store(request)

    # Should have a budget clarification question
    assert any("budget" in q.lower() for q in response.clarification_questions)


def test_get_session_intent_returns_none_for_missing() -> None:
    """get_session_intent returns None for a non-existent session."""
    session_id = "00000000-0000-0000-0000-000000000000"
    service = IntentService()
    result = service.get_session_intent(session_id)
    assert result is None
