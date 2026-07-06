"""Import XOVI Rankings CSV export (export-Rankings-*.csv)."""

from __future__ import annotations

import csv
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, TextIO, Union

from retourenking_seo_tool.config import XoviConfig
from retourenking_seo_tool.xovi.models import XoviFetchResult, XoviKeyword

logger = logging.getLogger(__name__)

PathLike = Union[str, Path]


def _parse_change(raw: str) -> tuple[int, bool]:
    raw = (raw or "").strip()
    if raw in ("", "N", "n"):
        # "N" = neu im XOVI-Export; kein API-change=199
        return 0, False
    try:
        return int(raw), False
    except ValueError:
        return 0, False


def _parse_row(row: dict[str, str]) -> Optional[XoviKeyword]:
    keyword = (row.get("Keyword") or "").strip().strip('"')
    if not keyword:
        return None

    try:
        rank = int(row.get("Position") or 0)
    except ValueError:
        rank = 0

    change, is_new = _parse_change(row.get("+/-", ""))

    return XoviKeyword(
        keyword=keyword,
        url=(row.get("Pfad") or "").split("?")[0],
        rank=rank,
        volume=int(row.get("Suchvolumen") or 0),
        cpc=float(row.get("CPC") or 0),
        competition=int(row.get("Mitbewerber") or 0),
        change=change,
        is_new=is_new,
        rankingvalue=float(row.get("Rankingvalue") or 0),
        maxvalue=float(row.get("Maxvalue") or 0),
        source="xovi_rankings_csv",
    )


def import_rankings_csv(
    path: PathLike,
    limit: Optional[int] = None,
    config: Optional[XoviConfig] = None,
) -> XoviFetchResult:
    """Import full XOVI rankings CSV (tab-separated).

    Typical exports contain 3000–5000+ keyword-URL rows.
    When limit is set, keeps best rank per keyword up to limit.
    """
    cfg = config or XoviConfig()
    max_keywords = limit or cfg.keyword_limit
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"XOVI CSV not found: {path}")

    rows: list[XoviKeyword] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            kw = _parse_row(row)
            if kw:
                rows.append(kw)

    logger.info("XOVI CSV imported %d raw rows from %s", len(rows), path.name)

    # Deduplicate: best rank per keyword, then cap at limit
    by_keyword: dict[str, XoviKeyword] = {}
    for kw in rows:
        key = kw.keyword.lower()
        if key not in by_keyword or kw.rank < by_keyword[key].rank:
            by_keyword[key] = kw

    keywords = sorted(by_keyword.values(), key=lambda k: (k.rank, -k.volume))
    if len(keywords) > max_keywords:
        keywords = keywords[:max_keywords]

    fetched_at = datetime.now(timezone.utc).isoformat()
    return XoviFetchResult(
        keywords=keywords,
        source="xovi_rankings_csv",
        fetched_at=fetched_at,
        urlpattern=cfg.urlpattern,
        total_available=len(by_keyword),
        pages_fetched=1,
    )


def import_rankings_csv_fileobj(
    fileobj: TextIO,
    filename: str = "upload.csv",
    limit: Optional[int] = None,
    config: Optional[XoviConfig] = None,
) -> XoviFetchResult:
    """Import from uploaded file object (e.g. Flask/FastAPI upload)."""
    cfg = config or XoviConfig()
    max_keywords = limit or cfg.keyword_limit

    rows: list[XoviKeyword] = []
    reader = csv.DictReader(fileobj, delimiter="\t")
    for row in reader:
        kw = _parse_row(row)
        if kw:
            rows.append(kw)

    by_keyword: dict[str, XoviKeyword] = {}
    for kw in rows:
        key = kw.keyword.lower()
        if key not in by_keyword or kw.rank < by_keyword[key].rank:
            by_keyword[key] = kw

    keywords = sorted(by_keyword.values(), key=lambda k: (k.rank, -k.volume))[:max_keywords]

    return XoviFetchResult(
        keywords=keywords,
        source="xovi_rankings_csv",
        fetched_at=datetime.now(timezone.utc).isoformat(),
        urlpattern=cfg.urlpattern,
        total_available=len(by_keyword),
        pages_fetched=1,
    )
