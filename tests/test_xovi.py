"""Tests for XOVI 5000/10000 keyword monitoring."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from retourenking_seo_tool.config import XoviConfig
from retourenking_seo_tool.xovi.analyzer import categorize_keywords, merge_keyword_sources
from retourenking_seo_tool.xovi.csv_importer import import_rankings_csv
from retourenking_seo_tool.xovi.models import XoviFetchResult, XoviKeyword

CSV_PATH = Path(
    "/home/ubuntu/.cursor/projects/workspace/uploads/export-Rankings-20260706053501_2085.csv"
)


class TestXoviConfig(unittest.TestCase):
    def test_default_limit_5000(self):
        cfg = XoviConfig()
        self.assertEqual(cfg.keyword_limit, 5000)

    def test_limit_10000(self):
        os.environ["XOVI_KEYWORD_LIMIT"] = "10000"
        cfg = XoviConfig()
        self.assertEqual(cfg.keyword_limit, 10000)
        del os.environ["XOVI_KEYWORD_LIMIT"]

    def test_api_pages_for_5000(self):
        cfg = XoviConfig(keyword_limit=5000)
        self.assertEqual(cfg.api_pages_needed, 5)


class TestCsvImporter(unittest.TestCase):
    @unittest.skipUnless(CSV_PATH.exists(), "CSV fixture missing")
    def test_import_full_csv(self):
        cfg = XoviConfig(keyword_limit=5000)
        result = import_rankings_csv(CSV_PATH, config=cfg)
        self.assertEqual(result.source, "xovi_rankings_csv")
        self.assertGreater(len(result.keywords), 1000)
        self.assertLessEqual(len(result.keywords), 5000)

    @unittest.skipUnless(CSV_PATH.exists(), "CSV fixture missing")
    def test_import_10000_cap(self):
        cfg = XoviConfig(keyword_limit=10000)
        result = import_rankings_csv(CSV_PATH, config=cfg)
        self.assertGreater(len(result.keywords), 2000)

    @unittest.skipUnless(CSV_PATH.exists(), "CSV fixture missing")
    def test_retouren_in_import(self):
        cfg = XoviConfig(keyword_limit=10000)
        result = import_rankings_csv(CSV_PATH, config=cfg)
        keywords = {k.keyword.lower(): k for k in result.keywords}
        self.assertIn("retouren", keywords)
        self.assertEqual(keywords["retouren"].rank, 1)
        self.assertEqual(keywords["retouren"].volume, 22200)


class TestAnalyzer(unittest.TestCase):
    def test_categorize(self):
        keywords = [
            XoviKeyword("retourenking", "https://retourenking.de/", 1, 1000),
            XoviKeyword("b-ware", "https://retourenking.de/", 4, 9900),
            XoviKeyword("bücher", "https://retourenking.de/buecher/", 20, 2900),
        ]
        result = categorize_keywords(keywords)
        self.assertEqual(len(result.brand), 1)
        self.assertEqual(len(result.quick_wins), 1)
        self.assertEqual(len(result.sleeping), 1)

    def test_merge_prefers_better_rank(self):
        api = XoviFetchResult(
            keywords=[XoviKeyword("b-ware", "https://retourenking.de/", 4, 9900)],
            source="xovi",
            fetched_at="",
            urlpattern="*.retourenking.de/*",
        )
        csv = XoviFetchResult(
            keywords=[
                XoviKeyword(
                    "b-ware",
                    "https://retourenking.de/info",
                    19,
                    9900,
                    source="xovi_rankings_csv",
                )
            ],
            source="xovi_rankings_csv",
            fetched_at="",
            urlpattern="*.retourenking.de/*",
        )
        merged = merge_keyword_sources(api, csv, prefer_source="xovi_rankings_csv")
        self.assertEqual(merged.keywords[0].rank, 4)


if __name__ == "__main__":
    unittest.main()
