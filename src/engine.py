"""Rule base and deterministic inference for the tomato health prototype."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from knowledge_base import load_knowledge


@dataclass(frozen=True)
class Fact:
    """A single yes/no/unknown observation and where it came from."""

    key: str
    value: bool | None
    source: str

    @property
    def label(self) -> str:
        return FACT_LABELS[self.key]


@dataclass(frozen=True)
class Source:
    """An extension reference supporting a rule's guidance."""

    title: str
    authors: str
    publisher: str
    url: str


@dataclass(frozen=True)
class Rule:
    """An IF-all-conditions-are-true rule and its user-facing advice."""

    rule_id: str
    diagnosis: str
    conditions: tuple[str, ...]
    recommendations: tuple[str, ...]
    sources: tuple[str, ...] = ()
    confidence_score: int = 50
    confidence_basis: str = ""
    confidence_modifiers: tuple[dict, ...] = ()


@dataclass(frozen=True)
class RuleMatch:
    rule: Rule
    supporting_facts: tuple[str, ...]
    missing_facts: tuple[str, ...]
    contradicting_facts: tuple[str, ...]
    supporting_context: tuple[str, ...] = ()

    @property
    def evidence_coverage_percent(self) -> int:
        """Percent of this rule's conditions explicitly confirmed true."""

        return round(100 * len(self.supporting_facts) / len(self.rule.conditions))

    @property
    def confidence_score(self) -> int:
        """Team-assigned rule certainty adjusted by confirmed context facts.

        This is a transparent expert-system estimate, not a calibrated
        probability of a plant diagnosis.
        """

        adjustment = sum(
            modifier["adjustment"]
            for modifier in self.rule.confidence_modifiers
            if modifier["fact"] in self.supporting_context
        )
        return max(0, min(95, self.rule.confidence_score + adjustment))


@dataclass(frozen=True)
class InferenceResult:
    matches: tuple[RuleMatch, ...]
    candidates: tuple[RuleMatch, ...]
    rejected: tuple[RuleMatch, ...]
    observed_fact_count: int


KNOWLEDGE = load_knowledge()
FACT_LABELS: dict[str, str] = {
    fact_id: definition["label"]
    for fact_id, definition in KNOWLEDGE["facts"].items()
}
OBSERVATION_FACT_KEYS: tuple[str, ...] = tuple(
    fact_id
    for fact_id, definition in KNOWLEDGE["facts"].items()
    if definition["kind"] == "observation"
)
OBSERVATION_GROUPS: tuple[dict, ...] = tuple(KNOWLEDGE["observation_groups"])
OBSERVATION_FACTS_BY_GROUP: dict[str, tuple[str, ...]] = {
    group["id"]: tuple(
        fact_id
        for fact_id in OBSERVATION_FACT_KEYS
        if KNOWLEDGE["facts"][fact_id]["group"] == group["id"]
    )
    for group in OBSERVATION_GROUPS
}
ENVIRONMENT_INPUTS: tuple[dict, ...] = tuple(KNOWLEDGE["environment_inputs"])
SOURCES: dict[str, Source] = {
    source_id: Source(
        title=source["title"],
        authors=source.get("authors", ""),
        publisher=source["publisher"],
        url=source["url"],
    )
    for source_id, source in KNOWLEDGE["sources"].items()
}
RULES: tuple[Rule, ...] = tuple(
    Rule(
        rule_id=definition["id"],
        diagnosis=definition["diagnosis"],
        conditions=tuple(definition["conditions"]),
        recommendations=tuple(definition["recommendations"]),
        sources=tuple(definition.get("sources", ())),
        confidence_score=definition["confidence_score"],
        confidence_basis=definition["confidence_basis"],
        confidence_modifiers=tuple(definition.get("confidence_modifiers", ())),
    )
    for definition in KNOWLEDGE["rules"]
)


def infer(facts: Mapping[str, Fact]) -> InferenceResult:
    """Match confirmed facts against YAML rules without inventing probabilities.

    A complete match requires every condition to be explicitly true. A false
    condition rejects that rule; an unknown condition leaves it as a candidate
    only when at least one other condition supports the pattern.
    """

    matches: list[RuleMatch] = []
    candidates: list[RuleMatch] = []
    rejected: list[RuleMatch] = []

    for rule in RULES:
        supporting: list[str] = []
        missing: list[str] = []
        contradicting: list[str] = []

        for key in rule.conditions:
            fact = facts.get(key)
            if fact is None or fact.value is None:
                missing.append(key)
            elif fact.value:
                supporting.append(key)
            else:
                contradicting.append(key)

        result = RuleMatch(
            rule=rule,
            supporting_facts=tuple(supporting),
            missing_facts=tuple(missing),
            contradicting_facts=tuple(contradicting),
            supporting_context=tuple(
                modifier["fact"]
                for modifier in rule.confidence_modifiers
                if (
                    (fact := facts.get(modifier["fact"])) is not None
                    and fact.value is modifier["when"]
                )
            ),
        )

        if not missing and not contradicting:
            matches.append(result)
        elif not contradicting and supporting:
            candidates.append(result)
        elif supporting or contradicting:
            rejected.append(result)

    candidates.sort(
        key=lambda result: (
            len(result.missing_facts),
            -len(result.supporting_facts),
            -len(result.rule.conditions),
            result.rule.rule_id,
        )
    )
    rejected.sort(
        key=lambda result: (
            -len(result.supporting_facts),
            len(result.contradicting_facts),
            result.rule.rule_id,
        )
    )

    return InferenceResult(
        matches=tuple(matches),
        candidates=tuple(candidates),
        rejected=tuple(rejected),
        observed_fact_count=sum(fact.value is not None for fact in facts.values()),
    )
