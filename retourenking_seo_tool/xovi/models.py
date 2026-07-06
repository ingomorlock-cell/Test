"""Data models for XOVI keyword rankings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class XoviKeyword:
    keyword: str
    url: str
    rank: int
    volume: int = 0
    cpc: float = 0.0
    competition: int = 0
    change: int = 0
    is_new: bool = False
    rankingvalue: float = 0.0
    maxvalue: float = 0.0
    source: str = "xovi"

    def to_audit_dict(self) -> dict:
        return {
            "keyword": self.keyword,
            "url": self.url,
            "rank": self.rank,
            "volume": self.volume,
            "cpc": self.cpc,
            "competition": self.competition,
            "change": self.change,
            "is_new": self.is_new,
        }


@dataclass
class XoviAnalysisResult:
    """Categorized keyword analysis (compatible with mega-export schema)."""

    brand: list[XoviKeyword] = field(default_factory=list)
    top3: list[XoviKeyword] = field(default_factory=list)
    quick_wins: list[XoviKeyword] = field(default_factory=list)
    sleeping: list[XoviKeyword] = field(default_factory=list)
    deep: list[XoviKeyword] = field(default_factory=list)
    other: list[XoviKeyword] = field(default_factory=list)
    new: list[XoviKeyword] = field(default_factory=list)

    @property
    def total(self) -> int:
        return (
            len(self.brand)
            + len(self.top3)
            + len(self.quick_wins)
            + len(self.sleeping)
            + len(self.deep)
            + len(self.other)
            + len(self.new)
        )

    def all_keywords(self) -> list[XoviKeyword]:
        return (
            self.brand
            + self.top3
            + self.quick_wins
            + self.sleeping
            + self.deep
            + self.other
            + self.new
        )

    def summary(self) -> dict:
        all_kw = self.all_keywords()
        ranks = [k.rank for k in all_kw] if all_kw else [0]
        return {
            "total": len(all_kw),
            "top3_count": len(self.top3) + len(self.brand),
            "quick_wins_count": len(self.quick_wins),
            "sleeping_count": len(self.sleeping),
            "deep_count": len(self.deep),
            "new_count": len(self.new),
            "brand_count": len(self.brand),
            "avg_position": round(sum(ranks) / len(ranks)) if ranks else 0,
            "with_volume": sum(1 for k in all_kw if k.volume > 0),
        }

    def to_export_dict(self) -> dict:
        return {
            "analysis": {
                "brand": [k.to_audit_dict() for k in self.brand],
                "top3": [k.to_audit_dict() for k in self.top3],
                "quick_wins": [k.to_audit_dict() for k in self.quick_wins],
                "sleeping": [k.to_audit_dict() for k in self.sleeping],
                "deep": [k.to_audit_dict() for k in self.deep],
                "other": [k.to_audit_dict() for k in self.other],
                "new": [k.to_audit_dict() for k in self.new],
                "summary": self.summary(),
            },
            "count": self.total,
        }


@dataclass
class XoviFetchResult:
    keywords: list[XoviKeyword]
    source: str
    fetched_at: str
    urlpattern: str
    total_available: Optional[int] = None
    pages_fetched: int = 1
