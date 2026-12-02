"""LLM provider abstraction for structured shopping intent extraction.

Defines the interface for LLM providers. Future providers (OpenAI, Anthropic,
etc.) implement this interface. A mock provider is provided for development
and testing and works independently of any external API availability.

API keys are read from environment variables and never exposed to the frontend.
"""

from abc import ABC, abstractmethod

import httpx

from app.core.config import get_settings
from app.schemas.intent import BudgetRange, ShoppingIntent


class LLMProviderError(Exception):
    """Raised when the LLM provider fails."""


class LLMProvider(ABC):
    """Abstract LLM provider for structured intent extraction."""

    @abstractmethod
    async def extract_intent(self, prompt: str, session_id: str | None = None) -> ShoppingIntent:
        """Extract structured shopping intent from a natural-language prompt."""
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable provider name (for logging/metrics)."""
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    """Development mock LLM provider.

    Returns deterministic structured intent without calling any external API.
    Used for local development and automated tests. All responses are
    clearly identified as mock data.
    """

    @property
    def name(self) -> str:
        return "mock_llm"

    async def extract_intent(self, prompt: str, session_id: str | None = None) -> ShoppingIntent:
        """Extract intent using keyword-based heuristic matching.

        This is a deterministic stand-in for an LLM. It recognises common
        Indian fashion shopping occasions, styles, colours, and budget
        mentions. Real LLM integration replaces this provider.
        """
        prompt_lower = prompt.lower()

        # Occasion detection
        occasion = None
        for kw in ["wedding", "sangeet", "reception", "festive", "party", "cocktail"]:
            if kw in prompt_lower:
                occasion = kw
                break
        if "office" in prompt_lower or "work" in prompt_lower:
            occasion = "office"
        if "goa" in prompt_lower or "vacation" in prompt_lower or "travel" in prompt_lower:
            occasion = "vacation"

        # Style detection
        styles = []
        for kw in ["elegant", "minimal", "casual", "formal", "traditional", "contemporary"]:
            if kw in prompt_lower:
                styles.append(kw)

        # Colour detection
        colours = []
        for kw in [
            "red",
            "blue",
            "green",
            "black",
            "white",
            "pink",
            "yellow",
            "maroon",
            "teal",
            "navy",
        ]:
            if kw in prompt_lower:
                colours.append(kw)

        # Category detection
        categories = []
        for kw in [
            "saree",
            "kurta",
            "dress",
            "sneakers",
            "footwear",
            "shirt",
            "trousers",
            "outfit",
        ]:
            if kw in prompt_lower:
                categories.append(kw)

        # Exclusion detection
        exclusions = []
        for kw in [
            "flashy",
            "bright",
            "loud",
            "expensive",
            "cheap",
        ]:
            if (
                f"not {kw}" in prompt_lower
                or f"no {kw}" in prompt_lower
                or f"without {kw}" in prompt_lower
            ):
                exclusions.append(kw)

        # Budget detection (₹ amounts)
        import re

        budget = None
        budget_match = re.search(r"₹?\s*(\d[\d,]*)\s*(?:to|-|–)\s*₹?\s*(\d[\d,]*)", prompt_lower)
        if budget_match:
            budget = {
                "min_inr": float(budget_match.group(1).replace(",", "")),
                "max_inr": float(budget_match.group(2).replace(",", "")),
                "currency": "INR",
            }
        else:
            max_match = re.search(r"(?:under|below|max|maximum|₹?)\s*(\d[\d,]*)", prompt_lower)
            if max_match:
                budget = {
                    "max_inr": float(max_match.group(1).replace(",", "")),
                    "currency": "INR",
                }

        # Missing information
        missing = []
        if not occasion:
            missing.append("shopping occasion")
        if not categories:
            missing.append("product category")
        if not budget:
            missing.append("budget")

        return ShoppingIntent(
            original_prompt=prompt,
            occasion=occasion,
            product_categories=categories,
            intended_usage=None,
            budget=BudgetRange(**budget) if budget else None,
            preferred_styles=styles,
            preferred_colours=colours,
            preferred_brands=[],
            explicit_exclusions=exclusions,
            inferred_preferences=[],
            confidence_score=0.7 if occasion and categories else 0.4,
            missing_information=missing,
            requires_clarification=len(missing) > 2,
        )


class OpenAILikeProvider(LLMProvider):
    """Future OpenAI-compatible provider using httpx directly.

    Not wired up by default. Configure LLM_PROVIDER and LLM_API_KEY in the
    environment to enable a real provider in a later phase.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.llm_api_key
        self._provider = settings.llm_provider or "openai"
        self._client = httpx.AsyncClient(timeout=30.0)

    @property
    def name(self) -> str:
        return f"{self._provider}_llm"

    async def extract_intent(self, prompt: str, session_id: str | None = None) -> ShoppingIntent:
        if not self._api_key:
            raise LLMProviderError("LLM_API_KEY not configured")

        # TODO: Implement real provider call when credentials are available.
        # For now, fall back to mock behaviour to avoid crashes.
        raise LLMProviderError(
            f"Provider '{self._provider}' not yet implemented. "
            "Set LLM_PROVIDER=mock for development."
        )

    async def close(self) -> None:
        await self._client.aclose()


def get_llm_provider() -> LLMProvider:
    """Factory returning the active LLM provider.

    Reads LLM_PROVIDER from the environment. Defaults to the mock provider
    which works without any external API credentials.
    """
    settings = get_settings()
    provider_name = (settings.llm_provider or "mock").lower()

    if provider_name == "mock":
        return MockLLMProvider()

    if provider_name in ("openai", "anthropic", "custom"):
        return OpenAILikeProvider()

    raise ValueError(f"Unknown LLM provider: {provider_name}")
