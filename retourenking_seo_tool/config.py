"""Configuration for Retourenking SEO Tool – XOVI keyword monitoring."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum


class XoviSource(str, Enum):
    API = "xovi"
    CSV = "xovi_rankings_csv"
    MERGED = "xovi_merged"


@dataclass
class XoviConfig:
    """XOVI fetch/import settings.

    XOVI API allows max 1000 rows per request; use pagination (skip) for more.
    CSV import has no hard limit – typical exports contain 3000–5000+ rows.
    """

    api_key: str = field(default_factory=lambda: os.getenv("XOVI_API_KEY", ""))
    urlpattern: str = field(
        default_factory=lambda: os.getenv("XOVI_URLPATTERN", "*.retourenking.de/*")
    )
    sengine: str = field(default_factory=lambda: os.getenv("XOVI_SENGINE", "google.de"))
    api_base: str = field(
        default_factory=lambda: os.getenv(
            "XOVI_API_BASE", "https://suite.xovi.net/api"
        )
    )

    # Keyword cap: 5000 (default) or 10000
    keyword_limit: int = field(
        default_factory=lambda: int(os.getenv("XOVI_KEYWORD_LIMIT", "5000"))
    )

    # API page size (XOVI max = 1000)
    api_page_size: int = 1000

    # Prefer CSV import when file is newer than API fetch
    prefer_csv_import: bool = field(
        default_factory=lambda: os.getenv("XOVI_PREFER_CSV", "true").lower()
        in ("1", "true", "yes")
    )

    # Rate limit between API pages (seconds)
    api_delay_seconds: float = field(
        default_factory=lambda: float(os.getenv("XOVI_API_DELAY", "0.5"))
    )

    def __post_init__(self) -> None:
        if self.keyword_limit not in (1000, 5000, 10000):
            # Allow any value 1000–10000 but warn via clamping
            self.keyword_limit = max(1000, min(10000, self.keyword_limit))
        self.api_page_size = min(1000, max(1, self.api_page_size))

    @property
    def api_pages_needed(self) -> int:
        """Number of paginated API calls required for keyword_limit."""
        return (self.keyword_limit + self.api_page_size - 1) // self.api_page_size

    @property
    def estimated_api_credits(self) -> int:
        """Rough credit estimate: 25 credits per 100 rows (getKeywords)."""
        rows = min(self.keyword_limit, 10000)
        return ((rows + 99) // 100) * 25


DEFAULT_CONFIG = XoviConfig()
