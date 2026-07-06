"""Background XOVI monitoring service – replaces 1000-keyword cap."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from retourenking_seo_tool.config import XoviConfig
from retourenking_seo_tool.xovi.analyzer import fetch_and_analyze
from retourenking_seo_tool.xovi.api_client import XoviApiClient, XoviApiError
from retourenking_seo_tool.xovi.csv_importer import import_rankings_csv
from retourenking_seo_tool.xovi.models import XoviFetchResult

logger = logging.getLogger(__name__)


class XoviMonitorService:
    """Orchestrates XOVI data collection for the SEO tool audit pipeline.

  Previous behaviour (v5.20.x):
    - API fetch capped at 1000 keywords
    - CSV import stored separately but audit used API subset only

  New behaviour (v5.21.0):
    - Configurable limit: 5000 (default) or 10000 via XOVI_KEYWORD_LIMIT
    - API: paginated getKeywords (1000 per page, skip for more)
    - CSV: full import from export-Rankings-*.csv
    - Audit uses merged dataset (CSV preferred when prefer_csv_import=true)
    """

    def __init__(self, config: Optional[XoviConfig] = None):
        self.config = config or XoviConfig()
        self.api = XoviApiClient(self.config)

    def fetch_api(self) -> XoviFetchResult:
        return self.api.fetch_keywords()

    def import_csv(self, path: str | Path) -> XoviFetchResult:
        return import_rankings_csv(path, config=self.config)

    def run(
        self,
        csv_path: Optional[str | Path] = None,
        use_api: bool = True,
        use_csv: bool = True,
    ) -> dict[str, Any]:
        """Run full XOVI sync and return analysis for audit integration."""
        api_result: Optional[XoviFetchResult] = None
        csv_result: Optional[XoviFetchResult] = None

        if use_csv and csv_path:
            path = Path(csv_path)
            if path.exists():
                csv_result = self.import_csv(path)
                logger.info("CSV import: %d keywords", len(csv_result.keywords))
            else:
                logger.warning("CSV path not found: %s", path)

        if use_api and self.config.api_key:
            try:
                api_result = self.fetch_api()
                logger.info("API fetch: %d keywords", len(api_result.keywords))
            except XoviApiError as e:
                logger.error("XOVI API failed: %s", e)
                if not csv_result:
                    raise

        if not api_result and not csv_result:
            raise ValueError("No XOVI data – configure API key or provide CSV path")

        analysis = fetch_and_analyze(
            api_result=api_result,
            csv_result=csv_result,
            config=self.config,
        )

        return {
            "xovi": analysis,
            "data_import": self._build_import_record(api_result, csv_result, analysis),
        }

    def _build_import_record(
        self,
        api_result: Optional[XoviFetchResult],
        csv_result: Optional[XoviFetchResult],
        analysis: dict,
    ) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        history: list[dict] = []

        if api_result:
            history.append(
                {
                    "count": len(api_result.keywords),
                    "imported_at": now,
                    "sengine": self.config.sengine,
                    "source": "xovi",
                    "tool_version": "5.21.0",
                    "urlpattern": self.config.urlpattern,
                    "pages_fetched": api_result.pages_fetched,
                    "keyword_limit": self.config.keyword_limit,
                }
            )

        if csv_result:
            history.append(
                {
                    "count": len(csv_result.keywords),
                    "imported_at": now,
                    "source": "xovi_rankings_csv",
                    "tool_version": "5.21.0",
                    "total_available": csv_result.total_available,
                }
            )

        return {
            "merged_count": analysis.get("count", 0),
            "keyword_limit": self.config.keyword_limit,
            "history": history,
            "uploaded_at": now,
        }

    def save_snapshot(self, output_path: str | Path, **run_kwargs: Any) -> Path:
        """Run sync and write JSON snapshot for audit pipeline."""
        result = self.run(**run_kwargs)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        logger.info("XOVI snapshot saved: %s", path)
        return path
