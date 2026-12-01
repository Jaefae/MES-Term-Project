"""Regression checks for source-linked, illustrative symptom patterns."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from engine import FACT_LABELS, Fact, infer  # noqa: E402


CASES_PATH = ROOT_DIR / "tests" / "fixtures" / "reference_cases.yaml"
CASES = yaml.safe_load(CASES_PATH.read_text(encoding="utf-8"))


class ReferenceCaseTests(unittest.TestCase):
    def test_source_linked_patterns_match_their_expected_rules(self) -> None:
        self.assertEqual(len(CASES), 13)
        for case in CASES:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["source"].startswith("https://"))
                values = {key: False for key in FACT_LABELS}
                values.update(case["facts"])
                facts = {
                    key: Fact(key=key, value=value, source="reference-case fixture")
                    for key, value in values.items()
                }

                result = infer(facts)

                self.assertIn(case["expected_rule"], [match.rule.rule_id for match in result.matches])

    def test_wilting_alone_remains_unresolved(self) -> None:
        facts = {
            key: Fact(key=key, value=None, source="reference-case fixture")
            for key in FACT_LABELS
        }
        facts["wilting"] = Fact(key="wilting", value=True, source="reference-case fixture")

        result = infer(facts)

        self.assertEqual(result.matches, ())
        self.assertTrue({"R7", "R8"}.issubset({item.rule.rule_id for item in result.candidates}))


if __name__ == "__main__":
    unittest.main()
