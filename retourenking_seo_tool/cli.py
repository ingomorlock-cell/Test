#!/usr/bin/env python3
"""CLI for XOVI keyword monitoring (5000/10000 keywords)."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from retourenking_seo_tool.config import XoviConfig
from retourenking_seo_tool.xovi.service import XoviMonitorService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Retourenking SEO Tool – XOVI sync (5000/10000 keywords)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        choices=[1000, 5000, 10000],
        default=None,
        help="Keyword limit (default: XOVI_KEYWORD_LIMIT env or 5000)",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        help="Path to export-Rankings-*.csv (XOVI rankings export)",
    )
    parser.add_argument(
        "--api-only",
        action="store_true",
        help="Only use XOVI API (no CSV)",
    )
    parser.add_argument(
        "--csv-only",
        action="store_true",
        help="Only use CSV import (no API)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Write JSON snapshot to file",
    )
    parser.add_argument(
        "--urlpattern",
        default=None,
        help="XOVI urlpattern (default: *.retourenking.de/*)",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    config = XoviConfig()
    if args.limit:
        config.keyword_limit = args.limit
    if args.urlpattern:
        config.urlpattern = args.urlpattern

    service = XoviMonitorService(config)

    try:
        result = service.run(
            csv_path=args.csv,
            use_api=not args.csv_only,
            use_csv=((bool(args.csv) and not args.api_only) or args.csv_only),
        )
    except (ValueError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    summary = result["xovi"].get("summary", {})
    print(f"XOVI sync complete: {summary.get('total', 0)} keywords")
    print(f"  Top 3:      {summary.get('top3_count', 0)}")
    print(f"  Quick wins: {summary.get('quick_wins_count', 0)}")
    print(f"  Sleeping:   {summary.get('sleeping_count', 0)}")
    print(f"  Avg pos:    {summary.get('avg_position', 0)}")
    print(f"  Limit:      {config.keyword_limit}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Snapshot: {args.output}")
    else:
        print(json.dumps({"summary": summary, "data_import": result["data_import"]}, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
