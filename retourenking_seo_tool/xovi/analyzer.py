"""Merge API + CSV keyword sources and run analysis on full dataset."""

from __future__ import annotations

import logging
from typing import Optional

from retourenking_seo_tool.config import XoviConfig, XoviSource
from retourenking_seo_tool.xovi.models import (
    XoviAnalysisResult,
    XoviFetchResult,
    XoviKeyword,
)

logger = logging.getLogger(__name__)

BRAND_KEYWORDS = frozenset(
    {
        "retourenking",
        "retouren king",
        "retourenking.de",
    }
)


def merge_keyword_sources(
    *sources: XoviFetchResult,
    limit: Optional[int] = None,
    prefer_source: Optional[str] = None,
) -> XoviFetchResult:
    """Merge multiple XOVI sources; per keyword keep best rank.

    prefer_source: when ranks equal, prefer this source (e.g. 'xovi_rankings_csv').
    """
    merged: dict[str, XoviKeyword] = {}
    source_priority = {
        "xovi_rankings_csv": 2,
        "xovi": 1,
        "xovi_merged": 0,
    }

    for src in sources:
        for kw in src.keywords:
            key = kw.keyword.lower()
            if key not in merged:
                merged[key] = kw
                continue

            existing = merged[key]
            if kw.rank < existing.rank:
                merged[key] = kw
            elif kw.rank == existing.rank:
                pref = source_priority.get(prefer_source or "", 0)
                kw_prio = source_priority.get(kw.source, 0)
                ex_prio = source_priority.get(existing.source, 0)
                if kw_prio > ex_prio:
                    merged[key] = kw

    keywords = sorted(merged.values(), key=lambda k: (k.rank, -k.volume))
    max_n = limit or len(keywords)
    keywords = keywords[:max_n]

    return XoviFetchResult(
        keywords=keywords,
        source=XoviSource.MERGED.value,
        fetched_at=sources[-1].fetched_at if sources else "",
        urlpattern=sources[-1].urlpattern if sources else "",
        total_available=len(merged),
        pages_fetched=sum(s.pages_fetched for s in sources),
    )


def categorize_keywords(
    keywords: list[XoviKeyword],
    brand_terms: Optional[frozenset[str]] = None,
) -> XoviAnalysisResult:
    """Categorize keywords for audit (top3, quick_wins, sleeping, deep, other)."""
    brand_terms = brand_terms or BRAND_KEYWORDS
    result = XoviAnalysisResult()

    for kw in keywords:
        if kw.is_new:
            result.new.append(kw)
            continue

        kw_lower = kw.keyword.lower()
        if any(b in kw_lower for b in brand_terms):
            result.brand.append(kw)
            continue

        if kw.rank <= 3:
            result.top3.append(kw)
        elif 4 <= kw.rank <= 15 and kw.volume >= 50:
            result.quick_wins.append(kw)
        elif 16 <= kw.rank <= 30 and kw.volume >= 200:
            result.sleeping.append(kw)
        elif kw.rank >= 50 and kw.volume >= 500:
            result.deep.append(kw)
        else:
            result.other.append(kw)

    return result


def analyze_keywords(fetch: XoviFetchResult) -> dict:
    """Full analysis output compatible with mega-export xovi section."""
    analysis = categorize_keywords(fetch.keywords)
    return {
        "count": analysis.total,
        "fetched_at": fetch.fetched_at,
        "urlpattern": fetch.urlpattern,
        "summary": analysis.summary(),
        "top_quick_wins": [
            k.to_audit_dict()
            for k in sorted(
                analysis.quick_wins, key=lambda x: -x.volume
            )[:25]
        ],
        "top_sleeping": [
            k.to_audit_dict()
            for k in sorted(
                analysis.sleeping, key=lambda x: -x.volume
            )[:25]
        ],
        "brand_keywords": [k.to_audit_dict() for k in analysis.brand],
        "analysis": analysis.to_export_dict()["analysis"],
        "source": fetch.source,
        "total_available": fetch.total_available,
        "pages_fetched": fetch.pages_fetched,
    }


def fetch_and_analyze(
    api_result: Optional[XoviFetchResult] = None,
    csv_result: Optional[XoviFetchResult] = None,
    config: Optional[XoviConfig] = None,
) -> dict:
    """Main entry: merge sources and analyze up to keyword_limit."""
    cfg = config or XoviConfig()
    sources = [s for s in (csv_result, api_result) if s is not None]

    if not sources:
        raise ValueError("At least one XOVI source (API or CSV) required")

    prefer = "xovi_rankings_csv" if cfg.prefer_csv_import and csv_result else "xovi"
    merged = merge_keyword_sources(
        *sources,
        limit=cfg.keyword_limit,
        prefer_source=prefer,
    )

    logger.info(
        "XOVI merged %d keywords (limit %d, sources: %s)",
        len(merged.keywords),
        cfg.keyword_limit,
        [s.source for s in sources],
    )

    return analyze_keywords(merged)
