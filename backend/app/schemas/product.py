"""Pydantic schemas for the product catalogue APIs."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductVariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    size: str | None = None
    colour: str | None = None
    variant_attributes: dict[str, Any] | None = None
    created_at: datetime


class MerchantListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    merchant: str
    current_price: float
    original_price: float | None = None
    currency: str = "INR"
    availability: str | None = None
    purchase_url: str | None = None
    last_updated: datetime


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    brand: str
    description: str | None = None
    category: str
    subcategory: str | None = None
    gender_audience: str | None = None
    style_tags: list[str] | None = None
    occasion_tags: list[str] | None = None
    image_references: list[str] | None = None
    variants: list[ProductVariantOut] = []
    merchant_listings: list[MerchantListingOut] = []
    created_at: datetime
    updated_at: datetime


class ProductListItemOut(BaseModel):
    """Flattened product representation for list endpoints (excludes variants/merchant details)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    brand: str
    description: str | None = None
    category: str
    subcategory: str | None = None
    gender_audience: str | None = None
    style_tags: list[str] | None = None
    occasion_tags: list[str] | None = None
    image_references: list[str] | None = None
    min_price: float | None = None
    currency: str = "INR"
    created_at: datetime


class PaginatedProductOut(BaseModel):
    items: list[ProductListItemOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ProductFilters(BaseModel):
    """Query parameters for filtering and searching products."""

    category: str | None = Field(
        default=None, description="Exact category match (e.g. ethnic_wear)"
    )
    subcategory: str | None = Field(default=None)
    brand: str | None = Field(default=None)
    gender: str | None = Field(default=None)
    occasion: str | None = Field(
        default=None, description="Match products tagged with this occasion"
    )
    style: str | None = Field(default=None, description="Match products tagged with this style")
    colour: str | None = Field(default=None, description="Match variants with this colour")
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    q: str | None = Field(default=None, description="Free-text search on name/brand/description")


class ProductDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    brand: str
    description: str | None = None
    category: str
    subcategory: str | None = None
    gender_audience: str | None = None
    style_tags: list[str] | None = None
    occasion_tags: list[str] | None = None
    image_references: list[str] | None = None
    variants: list[ProductVariantOut] = []
    merchant_listings: list[MerchantListingOut] = []
    created_at: datetime
    updated_at: datetime


class SimilarProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    brand: str
    category: str
    image_references: list[str] | None = None
    min_price: float | None = None
    currency: str = "INR"
    reason: str | None = None


class MerchantListingSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    merchant: str
    current_price: float
    currency: str = "INR"
    availability: str | None = None
