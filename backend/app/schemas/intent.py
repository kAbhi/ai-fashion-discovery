"""Pydantic schemas for structured shopping intent extraction.

Defines the structured output that the LLM produces from a customer's
natural-language shopping prompt. All fields are optional where information
may be missing; the service distinguishes between explicitly stated
requirements and inferred preferences.
"""

from pydantic import BaseModel, ConfigDict, Field


class BudgetRange(BaseModel):
    """Budget range extracted from the customer's prompt."""

    model_config = ConfigDict(from_attributes=True)

    min_inr: float | None = Field(default=None, ge=0, description="Minimum budget in Indian Rupees")
    max_inr: float | None = Field(default=None, ge=0, description="Maximum budget in Indian Rupees")
    currency: str = Field(default="INR", description="Currency code")


class ShoppingIntent(BaseModel):
    """Structured shopping intent extracted from a natural-language prompt.

    Fields marked with "explicit" were stated directly by the customer.
    Fields marked "inferred" were deduced by the LLM and should not be
    treated as confirmed requirements.
    """

    model_config = ConfigDict(from_attributes=True)

    original_prompt: str = Field(..., description="The customer's raw input")
    occasion: str | None = Field(default=None, description="Explicitly stated shopping occasion")
    product_categories: list[str] = Field(
        default_factory=list,
        description="Explicitly mentioned product categories",
    )
    intended_usage: str | None = Field(
        default=None, description="How the customer intends to use the product"
    )
    budget: BudgetRange | None = Field(default=None, description="Budget range from the prompt")
    preferred_styles: list[str] = Field(
        default_factory=list, description="Explicitly stated style preferences"
    )
    preferred_colours: list[str] = Field(
        default_factory=list, description="Explicitly stated colour preferences"
    )
    preferred_brands: list[str] = Field(
        default_factory=list, description="Explicitly stated brand preferences"
    )
    explicit_exclusions: list[str] = Field(
        default_factory=list,
        description="Things the customer explicitly does NOT want",
    )
    inferred_preferences: list[str] = Field(
        default_factory=list,
        description="LLM-inferred preferences (not confirmed requirements)",
    )
    confidence_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="LLM confidence in the extraction (0-1)",
    )
    missing_information: list[str] = Field(
        default_factory=list,
        description="Information the customer should clarify if it materially affects results",
    )
    requires_clarification: bool = Field(
        default=False,
        description="Whether the customer should be asked clarifying questions",
    )


class IntentExtractionRequest(BaseModel):
    """Request to extract structured intent from a shopping prompt."""

    prompt: str = Field(..., min_length=1, description="Customer's natural-language prompt")
    session_id: str | None = Field(
        default=None, description="Optional shopping session ID to associate"
    )


class IntentExtractionResponse(BaseModel):
    """Response from the intent extraction endpoint."""

    session_id: str
    intent: ShoppingIntent
    clarification_questions: list[str] = Field(
        default_factory=list,
        description="Lightweight questions to ask the customer, if any",
    )
    should_proceed: bool = Field(
        default=True,
        description="Whether to proceed with product search despite missing info",
    )
