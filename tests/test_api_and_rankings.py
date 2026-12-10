"""Offline unit tests for the CAIDA country reports project.

Save this file in the repository as tests/test_api_and_rankings.py.
Run from the repository root:
    python -m unittest discover -s tests -v
"""

from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

# The existing source directory has a hyphen in its name, so add it to the
# import path instead of importing it as a Python package.
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "country-report1"))

from caida_asn_rank import get_top_country_asns  # noqa: E402
from ihr_hegemony import create_rank_map, floor_to_15_minutes  # noqa: E402


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def asn_record(asn, code, rank):
    return {
        "node": {
            "asn": str(asn),
            "asnName": f"Example AS {asn}",
            "rank": rank,
            "country": {"iso": code},
            "cone": {"numberAsns": 50},
        }
    }


def asrank_page(edges, has_next):
    return {
        "data": {
            "asns": {
                "totalCount": 4,
                "edges": edges,
                "pageInfo": {"hasNextPage": has_next},
            }
        }
    }


class TestAsrankPagination(unittest.TestCase):
    @patch("caida_asn_rank.requests.post")
    def test_filters_by_country_and_removes_duplicates_across_pages(self, post):
        post.side_effect = [
            FakeResponse(asrank_page([
                asn_record(64500, "US", 1),
                asn_record(64501, "DE", 2),
            ], has_next=True)),
            FakeResponse(asrank_page([
                asn_record(64500, "US", 1),  # duplicate
                asn_record(64502, "US", 4),
            ], has_next=False)),
        ]

        result = get_top_country_asns("US", top_n=2, page_size=2)

        self.assertEqual(
            [int(item["asn"]) for item in result["top_asns"]],
            [64500, 64502],
        )
        self.assertEqual(result["total_country_asns"], 2)
        self.assertEqual(result["records_checked"], 4)
        self.assertEqual(post.call_count, 2)
        # The second request should start after the first two entries.
        self.assertEqual(post.call_args_list[1].kwargs["json"]["variables"]["offset"], 2)

    def test_rejects_unknown_country(self):
        with self.assertRaises(ValueError):
            get_top_country_asns("not-a-real-country-xyz")

    @patch("caida_asn_rank.requests.post")
    def test_reports_graphql_errors(self, post):
        post.return_value = FakeResponse({
            "errors": [{"message": "Simulated API error"}]
        })
        with self.assertRaisesRegex(RuntimeError, "Simulated API error"):
            get_top_country_asns("US")


class TestHegemonyUtilities(unittest.TestCase):
    def test_tied_hegemony_scores_share_rank(self):
        ranks = create_rank_map({101: 0.9, 102: 0.9, 103: 0.5})
        self.assertEqual(ranks[101], 1)
        self.assertEqual(ranks[102], 1)
        self.assertEqual(ranks[103], 3)

    def test_timestamp_rounds_down_to_quarter_hour(self):
        stamp = datetime(2026, 8, 20, 12, 43, 29, tzinfo=timezone.utc)
        rounded = floor_to_15_minutes(stamp)
        self.assertEqual(
            rounded,
            datetime(2026, 8, 20, 12, 30, tzinfo=timezone.utc),
        )


if __name__ == "__main__":
    unittest.main()
