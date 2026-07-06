"""XOVI API client with pagination for 5000–10000 keywords."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urljoin

import requests

from retourenking_seo_tool.config import XoviConfig
from retourenking_seo_tool.xovi.models import XoviFetchResult, XoviKeyword

logger = logging.getLogger(__name__)


class XoviApiError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"XOVI API error {code}: {message}")


class XoviApiClient:
    """Fetch domain keywords via XOVI getKeywords with skip/limit pagination."""

    def __init__(self, config: Optional[XoviConfig] = None):
        self.config = config or XoviConfig()

    def _build_url(
        self,
        limit: int,
        skip: int,
        date: Optional[str] = None,
    ) -> str:
        parts = [
            self.config.api_base.rstrip("/"),
            "keywords",
            "getKeywords",
            self.config.api_key,
            self.config.urlpattern,
            self.config.sengine,
            "json",
            str(limit),
            str(skip),
        ]
        if date:
            parts.append(date)
        return "/".join(parts)

    def _request_page(self, limit: int, skip: int) -> dict[str, Any]:
        if not self.config.api_key:
            raise XoviApiError("missing", "XOVI_API_KEY not configured")

        url = self._build_url(limit, skip)
        logger.info("XOVI API request: skip=%d limit=%d", skip, limit)

        response = requests.get(url, timeout=120)
        response.raise_for_status()
        data = response.json()

        code = str(data.get("apiErrorCode", ""))
        message = str(data.get("apiErrorMessage", ""))
        if code != "0":
            raise XoviApiError(code, message)

        return data

    def _parse_row(self, row: dict[str, Any]) -> XoviKeyword:
        change_raw = row.get("change", 0)
        try:
            change = int(change_raw)
        except (TypeError, ValueError):
            change = 0

        is_new = change == 199  # XOVI convention for new keywords

        return XoviKeyword(
            keyword=str(row.get("keyword", "")),
            url=str(row.get("url", "")),
            rank=int(row.get("position", 0) or 0),
            volume=int(row.get("sevo", 0) or 0),
            cpc=float(row.get("cpc", 0) or 0),
            competition=int(float(row.get("competitorDensity", 0) or 0)),
            change=0 if is_new else change,
            is_new=is_new,
            source="xovi",
        )

    def fetch_keywords(
        self,
        limit: Optional[int] = None,
    ) -> XoviFetchResult:
        """Fetch up to keyword_limit keywords using paginated API calls."""
        target = limit or self.config.keyword_limit
        page_size = self.config.api_page_size
        all_keywords: list[XoviKeyword] = []
        skip = 0
        pages = 0
        total_available: Optional[int] = None

        while len(all_keywords) < target:
            remaining = target - len(all_keywords)
            current_limit = min(page_size, remaining)

            data = self._request_page(current_limit, skip)
            rows = data.get("apiResult") or []

            if total_available is None and "resultCount" in data:
                try:
                    total_available = int(data["resultCount"])
                except (TypeError, ValueError):
                    pass

            if not rows:
                logger.info("XOVI API: no more rows at skip=%d", skip)
                break

            for row in rows:
                kw = self._parse_row(row)
                if kw.keyword:
                    all_keywords.append(kw)

            pages += 1
            skip += current_limit

            if len(rows) < current_limit:
                break

            if pages < self.config.api_pages_needed and len(all_keywords) < target:
                time.sleep(self.config.api_delay_seconds)

        fetched_at = datetime.now(timezone.utc).isoformat()
        logger.info(
            "XOVI API fetched %d keywords in %d pages (target %d)",
            len(all_keywords),
            pages,
            target,
        )

        return XoviFetchResult(
            keywords=all_keywords[:target],
            source="xovi",
            fetched_at=fetched_at,
            urlpattern=self.config.urlpattern,
            total_available=total_available,
            pages_fetched=pages,
        )
