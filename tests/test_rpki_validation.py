"""Offline unit tests for RPKI prefix-validation and radix-tree logic.

Place at: tests/test_rpki_validation.py

These tests use small synthetic RPKI records, not live network data.
Run from the repository root after installing dependencies:
    python -m unittest discover -s tests -v
"""

import contextlib
import io
import sys
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "country-report2"))

from rpki_lookup import (  # noqa: E402
    build_result_row,
    build_roa_radix,
    get_covering_vrps,
    parse_asn,
    parse_max_length,
    validate_asn,
    validate_prefix,
)


class TestRPKIPrefixValidation(unittest.TestCase):
    """Exercise the actual RPKI validation functions using synthetic data."""

    def make_tree(self, rows):
        columns = ["IP Prefix", "ASN", "Max Length", "trust_anchor"]
        df = pd.DataFrame(rows, columns=columns)
        with contextlib.redirect_stdout(io.StringIO()):
            return build_roa_radix(df)

    def test_exact_ipv4_prefix_is_valid(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 24, "arin")])
        self.assertEqual(validate_prefix("198.51.100.0/24", 64500, tree), "VALID")

    def test_more_specific_ipv4_prefix_within_max_length_is_valid(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 25, "arin")])
        self.assertEqual(validate_prefix("198.51.100.0/25", 64500, tree), "VALID")

    def test_wrong_origin_asn_is_invalid_asn(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 25, "arin")])
        self.assertEqual(validate_prefix("198.51.100.0/24", 64501, tree), "INVALID ASN")

    def test_more_specific_prefix_beyond_max_length_is_invalid_length(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 25, "arin")])
        self.assertEqual(validate_prefix("198.51.100.0/26", 64500, tree), "INVALID LENGTH")

    def test_missing_covered_prefix_is_unknown(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 24, "arin")])
        self.assertEqual(validate_prefix("203.0.113.0/24", 64500, tree), "UNKNOWN")

    def test_malformed_ip_prefix_is_unknown(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 24, "arin")])
        self.assertEqual(validate_prefix("not-a-prefix", 64500, tree), "UNKNOWN")

    def test_valid_authorization_takes_priority_over_other_invalid_candidates(self):
        tree = self.make_tree([
            ("198.51.100.0/24", "AS64501", 24, "arin"),
            ("198.51.100.0/24", "AS64500", 25, "arin"),
        ])
        self.assertEqual(validate_prefix("198.51.100.0/25", 64500, tree), "VALID")

    def test_covering_parent_prefix_is_found(self):
        tree = self.make_tree([
            ("198.51.0.0/16", "AS64500", 24, "arin"),
            ("198.51.100.0/24", "AS64501", 24, "arin"),
        ])
        network, matches = get_covering_vrps("198.51.100.0/24", tree)
        self.assertEqual(str(network), "198.51.100.0/24")
        self.assertEqual({match["asn"] for match in matches}, {64500, 64501})
        self.assertEqual(validate_prefix("198.51.100.0/24", 64500, tree), "VALID")

    def test_ipv6_validation_respects_max_length(self):
        tree = self.make_tree([("2001:db8::/32", "AS64500", 48, "arin")])
        self.assertEqual(validate_prefix("2001:db8:1::/48", 64500, tree), "VALID")
        self.assertEqual(
            validate_prefix("2001:db8:1::/64", 64500, tree), "INVALID LENGTH"
        )

    def test_duplicate_and_bad_vrp_rows_are_excluded(self):
        tree = self.make_tree([
            ("198.51.100.0/24", "AS64500", 24, "arin"),
            ("198.51.100.0/24", "AS64500", 24, "arin"),  # duplicate
            ("not-an-ip-prefix", "AS64500", 24, "arin"),  # malformed
            ("203.0.113.0/24", "AS64501", 40, "arin"),  # invalid max length
        ])
        _, matches = get_covering_vrps("198.51.100.0/24", tree)
        self.assertEqual(len(matches), 1)
        self.assertEqual(len(tree.prefixes()), 1)

    def test_validate_asn_aggregates_classification_counts(self):
        tree = self.make_tree([("198.51.100.0/24", "AS64500", 25, "arin")])
        prefixes = [
            "198.51.100.0/24",  # valid
            "198.51.100.0/26",  # invalid length
            "203.0.113.0/24",  # unknown
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            counts = validate_asn(64500, prefixes, tree)
        self.assertEqual(counts, {
            "VALID": 1,
            "INVALID ASN": 0,
            "INVALID LENGTH": 1,
            "UNKNOWN": 1,
        })

    def test_report_row_calculates_coverage_and_invalid_percentages(self):
        info = {"country_rank": 1, "asn": 64500, "name": "Example Network", "asrank": 10}
        row = build_result_row(
            info,
            ["198.51.100.0/24", "198.51.100.0/26", "203.0.113.0/24"],
            {"VALID": 1, "INVALID ASN": 0, "INVALID LENGTH": 1, "UNKNOWN": 1},
        )
        self.assertEqual(row["RPKI Coverage"], "66.67%")
        self.assertEqual(row["Invalid"], "33.33%")
        self.assertEqual(row["BGP Prefixes"], 3)
        self.assertEqual(row["IPv4 Prefixes"], 3)

    def test_asn_and_max_length_parsing(self):
        import ipaddress
        network = ipaddress.ip_network("198.51.100.0/24")
        self.assertEqual(parse_asn("AS64500"), 64500)
        self.assertIsNone(parse_asn("bad-origin"))
        self.assertEqual(parse_max_length(None, network), 24)
        self.assertIsNone(parse_max_length(40, network))


if __name__ == "__main__":
    unittest.main()
