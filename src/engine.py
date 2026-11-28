"""Rule base and deterministic inference for the tomato health prototype."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


FACT_LABELS: dict[str, str] = {
    "lower_brown_spots_rings": "Lower leaves have brown spots with rings",
    "lower_many_gray_spots": "Lower leaves have many small spots with gray centers",
    "large_greasy_patches": "Leaves have large, greasy-looking patches",
    "wilting": "The plant is wilting",
    "stem_brown_inside": "The stem is brown inside",
    "fruit_sunken_spot_bottom": "Fruit has a dark, sunken spot on the bottom",
    "lower_yellow_no_spots": "Lower leaves are evenly yellow with no spots",
    "leaves_eaten": "Leaves have been eaten",
    "dark_droppings": "Dark droppings are visible on the plant",
    "flowers_drop": "Flowers are dropping",
    "very_hot_or_cold": "The plant has experienced very hot or cold temperatures",
    "soil_dry": "The soil is dry",
    "soil_moist": "The soil is moist",
    "soil_soggy": "The soil is soggy",
    "cool_wet_weather": "The weather has been cool and wet",
}


OBSERVATION_FACT_KEYS: tuple[str, ...] = (
    "lower_brown_spots_rings",
    "lower_many_gray_spots",
    "large_greasy_patches",
    "wilting",
    "stem_brown_inside",
    "fruit_sunken_spot_bottom",
    "lower_yellow_no_spots",
    "leaves_eaten",
    "dark_droppings",
    "flowers_drop",
    "very_hot_or_cold",
)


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


@dataclass(frozen=True)
class RuleMatch:
    rule: Rule
    supporting_facts: tuple[str, ...]
    missing_facts: tuple[str, ...]
    contradicting_facts: tuple[str, ...]


@dataclass(frozen=True)
class InferenceResult:
    matches: tuple[RuleMatch, ...]
    candidates: tuple[RuleMatch, ...]
    rejected: tuple[RuleMatch, ...]
    observed_fact_count: int


SOURCES: dict[str, Source] = {
    "umass_leaf_blights": Source(
        title="Tomato, Leaf Blights",
        authors="Bess Dicklow, Andy Cavanagh, and Ruth Hazzard",
        publisher="UMass Extension Vegetable Program",
        url="https://www.umass.edu/agriculture-food-environment/vegetable/fact-sheets/tomato-leaf-blights",
    ),
    "ncstate_late_blight": Source(
        title="Tomato Late Blight Vegetable Pathology Factsheets",
        authors="Lina Quesada-Ocampo, Inga Meadows, Ella Hinchliffe, and Sara Villani",
        publisher="NC State Extension",
        url="https://content.ces.ncsu.edu/tomato-late-blight",
    ),
    "uf_ifas_nitrogen": Source(
        title="Plant Tissue Analysis and Interpretation for Vegetable Crops in Florida (HS964)",
        authors="George Hochmuth and Edward A. Hanlon",
        publisher="UF/IFAS Extension",
        url="https://ask.ifas.ufl.edu/publication/EP081/pdf",
    ),
}


RULES: tuple[Rule, ...] = (
    Rule(
        "R1",
        "Possible early blight",
        ("lower_brown_spots_rings",),
        (
            "Remove affected leaves.",
            "Keep foliage dry by watering at the soil base and improving airflow around plants.",
            "After harvest, remove plant debris and avoid planting tomatoes in the same spot for at least two years.",
        ),
        sources=("umass_leaf_blights",),
    ),
    Rule(
        "R2",
        "Possible Septoria leaf spot",
        ("lower_many_gray_spots",),
        (
            "Remove affected leaves.",
            "Keep leaves dry and improve airflow around the plant.",
            "Most tomato varieties are susceptible, so variety choice alone may not prevent this disease.",
        ),
        sources=("umass_leaf_blights",),
    ),
    Rule(
        "R3",
        "Possible late blight",
        ("large_greasy_patches", "cool_wet_weather"),
        (
            "Act quickly: remove infected plants and fruit, and inspect nearby plants often.",
            "Avoid prolonged leaf wetness and seek local extension guidance promptly because this pattern can spread quickly.",
            "Fungicides may not control the disease once it is established; follow product labels if using a treatment.",
        ),
        sources=("ncstate_late_blight",),
    ),
    Rule(
        "R4",
        "Possible Fusarium wilt",
        ("wilting", "soil_moist", "stem_brown_inside"),
        (
            "The proposed rule recommends removing the affected plant.",
            "Rotate the location used for future tomato plants.",
        ),
    ),
    Rule(
        "R5",
        "Possible blossom-end rot",
        ("fruit_sunken_spot_bottom",),
        (
            "Keep watering consistent.",
            "Check that soil moisture stays even as fruit develops.",
        ),
    ),
    Rule(
        "R6",
        "Possible nitrogen deficiency",
        ("lower_yellow_no_spots",),
        (
            "Confirm low nitrogen with a soil or plant tissue test before adding fertilizer.",
            "If a test confirms deficiency, apply fertilizer according to the results and product label.",
        ),
        sources=("uf_ifas_nitrogen",),
    ),
    Rule(
        "R7",
        "Possible underwatering",
        ("wilting", "soil_dry"),
        ("Water deeply, then check soil moisture before watering again.",),
    ),
    Rule(
        "R8",
        "Possible overwatering",
        ("wilting", "soil_soggy"),
        (
            "Water less often and allow the soil to drain.",
            "Check that the container or planting area has adequate drainage.",
        ),
    ),
    Rule(
        "R9",
        "Possible hornworm damage",
        ("leaves_eaten", "dark_droppings"),
        ("Inspect the plant and handpick visible hornworms.",),
    ),
    Rule(
        "R10",
        "Possible temperature stress",
        ("flowers_drop", "very_hot_or_cold"),
        (
            "Wait for temperatures to improve.",
            "Provide shade during excessive heat when practical.",
        ),
    ),
)


def infer(facts: Mapping[str, Fact]) -> InferenceResult:
    """Match confirmed facts against rules without inventing probabilities.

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
