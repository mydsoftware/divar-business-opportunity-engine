"""Stable API v1 DTOs. Domain persistence models are intentionally separate."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator, model_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ServiceCode(StrEnum):
    AD_OPTIMIZATION = "ad_optimization"
    PRODUCT_CONTENT = "product_content"
    WEBSITE_BUILDER = "website_builder"


class OpportunityStatus(StrEnum):
    NEW = "new"
    REVIEWED = "reviewed"
    QUALIFIED = "qualified"
    DISMISSED = "dismissed"
    CONVERTED = "converted"


class OrderStatus(StrEnum):
    DRAFT = "draft"
    PENDING_DEPOSIT = "pending_deposit"
    DEPOSIT_PAID = "deposit_paid"
    PROCESSING = "processing"
    QUALITY_REVIEW = "quality_review"
    AWAITING_BALANCE = "awaiting_balance"
    PAID = "paid"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    FAILED = "failed"


class PaymentKind(StrEnum):
    DEPOSIT = "deposit"
    BALANCE = "balance"


class HealthResponse(ApiModel):
    status: Literal["ok"]
    service: Literal["business-opportunity-engine"]


class ApiVersionResponse(ApiModel):
    name: Literal["Business Opportunity Engine"]
    api_version: Literal["v1"]


class PageMeta(ApiModel):
    limit: int = Field(ge=1, le=100)
    next_cursor: str | None = Field(default=None, max_length=512)


class NormalizedAdRead(ApiModel):
    id: UUID
    source: Literal["divar"]
    source_record_id: str = Field(min_length=1, max_length=160)
    source_url: AnyHttpUrl | None = None
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=20_000)
    category_path: list[str] = Field(min_length=1, max_length=12)
    observed_at: datetime
    content_fingerprint: str = Field(pattern=r"^[a-f0-9]{32,128}$")

    @field_validator("observed_at")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observed_at must include a timezone")
        return value


class OpportunityRead(ApiModel):
    id: UUID
    business_id: UUID
    service_code: ServiceCode
    score: int = Field(ge=0, le=100)
    score_version: str = Field(min_length=1, max_length=40)
    reasons: list[str] = Field(min_length=1, max_length=30)
    status: OpportunityStatus
    assessed_at: datetime


class ServiceOfferRead(ApiModel):
    code: ServiceCode
    version: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2_000)
    price_minor: int = Field(ge=0)
    currency: Literal["IRR", "IRT"]
    deposit_percent: int = Field(ge=1, le=99)
    active: bool


class OrderCreateRequest(ApiModel):
    service_code: ServiceCode
    service_version: str = Field(min_length=1, max_length=40)
    input_payload: dict[str, Any] = Field(default_factory=dict)
    terms_accepted: Literal[True]
    privacy_notice_version: str = Field(min_length=1, max_length=40)

    @model_validator(mode="after")
    def bound_payload_size(self) -> "OrderCreateRequest":
        if len(self.input_payload) > 50:
            raise ValueError("input_payload may contain at most 50 top-level fields")
        return self


class PaymentIntentRequest(ApiModel):
    payment_kind: PaymentKind
    # Amount and currency are deliberately absent: the server calculates them from the order snapshot.


class PaymentIntentRead(ApiModel):
    payment_id: UUID
    order_id: UUID
    payment_kind: PaymentKind
    amount_minor: int = Field(gt=0)
    currency: Literal["IRR", "IRT"]
    checkout_url: AnyHttpUrl
    expires_at: datetime


class OrderRead(ApiModel):
    id: UUID
    service_code: ServiceCode
    service_version: str
    status: OrderStatus
    total_minor: int = Field(ge=0)
    paid_minor: int = Field(ge=0)
    currency: Literal["IRR", "IRT"]
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def paid_amount_cannot_exceed_total(self) -> "OrderRead":
        if self.paid_minor > self.total_minor:
            raise ValueError("paid_minor cannot exceed total_minor")
        return self


PositivePageSize = Annotated[int, Field(ge=1, le=100)]
