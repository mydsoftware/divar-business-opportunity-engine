from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.schemas import (
    NormalizedAdRead,
    OpportunityRead,
    OrderCreateRequest,
    OrderRead,
    PaymentIntentRequest,
)
from pydantic import ValidationError


def test_normalized_ad_requires_timezone_aware_observed_at() -> None:
    payload = {
        "id": str(uuid4()),
        "source": "divar",
        "source_record_id": "ad-123",
        "title": "عنوان آگهی",
        "category_path": ["کالا", "موبایل"],
        "observed_at": "2026-12-26T08:00:00",
        "content_fingerprint": "a" * 64,
    }
    with pytest.raises(ValidationError):
        NormalizedAdRead.model_validate(payload)


def test_normalized_ad_accepts_aware_timestamp() -> None:
    ad = NormalizedAdRead(
        id=uuid4(),
        source="divar",
        source_record_id="ad-123",
        title="عنوان آگهی",
        category_path=["کالا", "موبایل"],
        observed_at=datetime.now(UTC),
        content_fingerprint="b" * 64,
    )
    assert ad.observed_at.tzinfo is not None


def test_order_request_requires_explicit_terms_acceptance() -> None:
    with pytest.raises(ValidationError):
        OrderCreateRequest(
            service_code="ad_optimization",
            service_version="1.0",
            input_payload={},
            privacy_notice_version="2026-01",
        )


def test_order_request_rejects_unknown_fields_and_client_price() -> None:
    with pytest.raises(ValidationError):
        OrderCreateRequest(
            service_code="ad_optimization",
            service_version="1.0",
            input_payload={},
            terms_accepted=True,
            privacy_notice_version="2026-01",
            price_minor=1,
        )


def test_payment_intent_never_accepts_client_amount() -> None:
    with pytest.raises(ValidationError):
        PaymentIntentRequest.model_validate({"payment_kind": "deposit", "amount_minor": 100})


def test_order_paid_amount_must_not_exceed_total() -> None:
    with pytest.raises(ValidationError):
        OrderRead(
            id=uuid4(),
            service_code="website_builder",
            service_version="1.0",
            status="paid",
            total_minor=100,
            paid_minor=101,
            currency="IRR",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )


def test_opportunity_score_is_bounded() -> None:
    with pytest.raises(ValidationError):
        OpportunityRead(
            id=uuid4(), business_id=uuid4(), service_code="product_content",
            score=101, score_version="1", reasons=["evidence"], status="new",
            assessed_at=datetime.now(UTC),
        )


def test_order_timestamps_must_include_timezone() -> None:
    with pytest.raises(ValidationError):
        OrderRead(
            id=uuid4(),
            service_code="website_builder",
            service_version="1.0",
            status="processing",
            total_minor=100,
            paid_minor=0,
            currency="IRR",
            created_at="2026-12-26T08:00:00",
            updated_at=datetime.now(UTC),
        )
