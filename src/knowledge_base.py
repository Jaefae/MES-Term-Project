"""Load and validate the declarative tomato knowledge base."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


KB_PATH = Path(__file__).with_name("knowledge.yaml")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Invalid tomato knowledge base: {message}")


def validate(kb: Any) -> None:
    """Raise ValueError when facts, inputs, rules, or sources are inconsistent."""

    _require(isinstance(kb, dict), "the YAML root must be a mapping")
    _require(kb.get("version") == 1, "unsupported or missing schema version")

    groups = kb.get("observation_groups")
    facts = kb.get("facts")
    rules = kb.get("rules")
    sources = kb.get("sources")
    environment_inputs = kb.get("environment_inputs")
    _require(
        isinstance(groups, list) and groups,
        "observation_groups must be a non-empty list",
    )
    _require(isinstance(facts, dict) and facts, "facts must be a non-empty mapping")
    _require(isinstance(rules, list) and rules, "rules must be a non-empty list")
    _require(isinstance(sources, dict), "sources must be a mapping")
    _require(isinstance(environment_inputs, list), "environment_inputs must be a list")

    group_ids: set[str] = set()
    for group in groups:
        _require(isinstance(group, dict), "each observation group must be a mapping")
        group_id, label = group.get("id"), group.get("label")
        _require(isinstance(group_id, str) and group_id, "each observation group needs an id")
        _require(group_id not in group_ids, f"duplicate observation group '{group_id}'")
        _require(isinstance(label, str) and label, f"group '{group_id}' needs a label")
        column = group.get("column")
        _require(
            isinstance(column, int) and not isinstance(column, bool) and column in (0, 1),
            f"group '{group_id}' column must be 0 or 1",
        )
        group_ids.add(group_id)

    environment_fact_ids: set[str] = set()
    for fact_id, fact in facts.items():
        _require(isinstance(fact, dict), f"fact '{fact_id}' must be a mapping")
        _require(
            isinstance(fact.get("label"), str) and fact["label"],
            f"fact '{fact_id}' needs a label",
        )
        kind = fact.get("kind")
        _require(
            isinstance(kind, str) and kind in {"observation", "environment"},
            f"fact '{fact_id}' has an invalid kind",
        )
        if kind == "observation":
            fact_group = fact.get("group")
            _require(
                isinstance(fact_group, str) and fact_group in group_ids,
                f"observation fact '{fact_id}' refers to an unknown group",
            )
        else:
            environment_fact_ids.add(fact_id)

    covered_environment_facts: set[str] = set()
    input_ids: set[str] = set()
    for item in environment_inputs:
        _require(isinstance(item, dict), "each environment input must be a mapping")
        input_id, label, options = item.get("id"), item.get("label"), item.get("options")
        _require(isinstance(input_id, str) and input_id, "each environment input needs an id")
        _require(input_id not in input_ids, f"duplicate environment input '{input_id}'")
        _require(isinstance(label, str) and label, f"environment input '{input_id}' needs a label")
        _require(
            isinstance(item.get("source"), str) and item["source"],
            f"input '{input_id}' needs a source label",
        )
        _require(isinstance(options, dict) and options, f"environment input '{input_id}' needs options")
        input_ids.add(input_id)
        for option_label, option in options.items():
            _require(isinstance(option_label, str) and option_label, f"input '{input_id}' option needs a label")
            _require(
                isinstance(option, dict),
                f"option '{option_label}' in '{input_id}' must be a mapping",
            )
            option_source = option.get("source", item["source"])
            _require(
                isinstance(option_source, str) and option_source,
                f"option '{option_label}' in '{input_id}' needs a source label",
            )
            option_facts = option.get("facts")
            _require(
                isinstance(option_facts, dict) and option_facts,
                f"option '{option_label}' in '{input_id}' needs facts",
            )
            for fact_id, value in option_facts.items():
                _require(
                    fact_id in environment_fact_ids,
                    f"input '{input_id}' refers to non-environment fact '{fact_id}'",
                )
                _require(
                    value is None or isinstance(value, bool),
                    f"input '{input_id}' must assign true, false, or null",
                )
                covered_environment_facts.add(fact_id)

    _require(
        covered_environment_facts == environment_fact_ids,
        "every environment fact must be represented by an input option",
    )

    rule_ids: set[str] = set()
    for rule in rules:
        _require(isinstance(rule, dict), "each rule must be a mapping")
        rule_id = rule.get("id")
        _require(isinstance(rule_id, str) and rule_id, "each rule needs an id")
        _require(rule_id not in rule_ids, f"duplicate rule id '{rule_id}'")
        _require(
            isinstance(rule.get("diagnosis"), str) and rule["diagnosis"],
            f"rule '{rule_id}' needs a diagnosis",
        )
        conditions = rule.get("conditions")
        _require(isinstance(conditions, list) and conditions, f"rule '{rule_id}' needs conditions")
        _require(
            all(isinstance(fact_id, str) for fact_id in conditions),
            f"rule '{rule_id}' conditions must be fact ids",
        )
        _require(len(conditions) == len(set(conditions)), f"rule '{rule_id}' repeats a condition")
        for fact_id in conditions:
            _require(fact_id in facts, f"rule '{rule_id}' refers to unknown fact '{fact_id}'")
        recommendations = rule.get("recommendations")
        _require(
            isinstance(recommendations, list)
            and recommendations
            and all(isinstance(item, str) and item for item in recommendations),
            f"rule '{rule_id}' needs non-empty recommendation strings",
        )
        rule_sources = rule.get("sources", [])
        _require(
            isinstance(rule_sources, list),
            f"rule '{rule_id}' sources must be a list",
        )
        for source_id in rule_sources:
            _require(
                isinstance(source_id, str) and source_id in sources,
                f"rule '{rule_id}' refers to unknown source '{source_id}'",
            )
        rule_ids.add(rule_id)

    for source_id, source in sources.items():
        _require(isinstance(source, dict), f"source '{source_id}' must be a mapping")
        for key in ("title", "publisher", "url"):
            _require(isinstance(source.get(key), str) and source[key], f"source '{source_id}' needs '{key}'")
        _require(source["url"].startswith("https://"), f"source '{source_id}' must use HTTPS")


def load_knowledge(path: Path = KB_PATH) -> dict[str, Any]:
    """Read YAML safely and validate it before the app uses any rules."""

    try:
        kb = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"Could not parse tomato knowledge base at {path}: {error}") from error
    validate(kb)
    return kb
