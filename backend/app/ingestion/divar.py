"""Orchestrate one bounded Divar search-page ingestion into PostgreSQL."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.divar_adapter import DivarClient, DivarParser, NormalizedAd


class AdRepository(Protocol):
    def save(self, ad: NormalizedAd) -> tuple[UUID, bool, bool]:
        """Return (ad_id, created, content_changed)."""
        ...


@dataclass(frozen=True)
class IngestionSummary:
    collected: int
    created: int
    updated: int
    unchanged: int


class DivarIngestionService:
    """Collect a single public search page and persist normalized ads sequentially."""

    def __init__(
        self,
        *,
        client: DivarClient,
        repository: AdRepository,
        parser: DivarParser | None = None,
    ) -> None:
        self.client = client
        self.repository = repository
        self.parser = parser or DivarParser()

    async def ingest(self, search_url: str) -> IngestionSummary:
        html = await self.client.fetch_search_html(search_url)
        cards = self.parser.parse_search_results(html, base_url=search_url)
        created = updated = unchanged = 0
        for card in cards:
            detail_html = await self.client.fetch_ad_html(str(card.source_url))
            try:
                ad = self.parser.parse_detail(
                    detail_html,
                    url=str(card.source_url),
                    observed_at=card.observed_at,
                )
            except ValueError:
                ad = card
            _, was_created, content_changed = self.repository.save(ad)
            if was_created:
                created += 1
            elif content_changed:
                updated += 1
            else:
                unchanged += 1
        return IngestionSummary(
            collected=len(cards),
            created=created,
            updated=updated,
            unchanged=unchanged,
        )
