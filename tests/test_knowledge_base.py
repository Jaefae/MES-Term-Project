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
    def test_yaml_defines_thirteen_sourced_rules_and_multimedia_facts(self) -> None:
        knowledge = load_knowledge()

        self.assertEqual(len(knowledge["rules"]), 13)
        self.assertIn("leaf_stippling", knowledge["facts"])
        self.assertIn("fine_webbing", knowledge["facts"])
        self.assertIn("dark_water_soaked_leaf_spots", knowledge["facts"])
        self.assertIn("yellow_halo_spots", knowledge["facts"])
        self.assertIn("sunscald_visual", knowledge["facts"])
        self.assertTrue(all(rule["sources"] for rule in knowledge["rules"]))
        self.assertTrue(all(0 <= rule["confidence_score"] < 100 for rule in knowledge["rules"]))

    def test_validator_rejects_a_rule_with_an_unknown_fact(self) -> None:
        knowledge = copy.deepcopy(load_knowledge())
        knowledge["rules"][0]["conditions"].append("fact_that_does_not_exist")

        with self.assertRaisesRegex(ValueError, "unknown fact"):
            validate(knowledge)

    def test_validator_rejects_an_uncited_rule(self) -> None:
        knowledge = copy.deepcopy(load_knowledge())
        knowledge["rules"][0]["sources"] = []

        with self.assertRaisesRegex(ValueError, "must cite at least one source"):
            validate(knowledge)

    def test_validator_rejects_a_missing_reference_image(self) -> None:
        knowledge = copy.deepcopy(load_knowledge())
        knowledge["facts"]["lower_brown_spots_rings"]["image"] = "images/missing.jpg"

        with self.assertRaisesRegex(ValueError, "refers to a missing image"):
            validate(knowledge)

    def test_validator_rejects_a_confidence_modifier_on_an_observation(self) -> None:
        knowledge = copy.deepcopy(load_knowledge())
        knowledge["rules"][0]["confidence_modifiers"] = [
            {
                "fact": "wilting",
                "when": True,
                "adjustment": 5,
                "rationale": "invalid context type",
            }
        ]

        with self.assertRaisesRegex(ValueError, "non-environment fact"):
            validate(knowledge)


if __name__ == "__main__":
    unittest.main()
