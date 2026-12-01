"""Checks for the declarative knowledge data and its validation rules."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from knowledge_base import load_knowledge, validate  # noqa: E402


class KnowledgeBaseTests(unittest.TestCase):
    def test_yaml_defines_twelve_rules_and_the_new_facts(self) -> None:
        knowledge = load_knowledge()

        self.assertEqual(len(knowledge["rules"]), 12)
        self.assertIn("leaf_stippling", knowledge["facts"])
        self.assertIn("fine_webbing", knowledge["facts"])
        self.assertIn("dark_water_soaked_leaf_spots", knowledge["facts"])
        self.assertIn("yellow_halo_spots", knowledge["facts"])

    def test_validator_rejects_a_rule_with_an_unknown_fact(self) -> None:
        knowledge = copy.deepcopy(load_knowledge())
        knowledge["rules"][0]["conditions"].append("fact_that_does_not_exist")

        with self.assertRaisesRegex(ValueError, "unknown fact"):
            validate(knowledge)


if __name__ == "__main__":
    unittest.main()
