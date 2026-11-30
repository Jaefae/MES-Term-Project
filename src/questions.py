"""Streamlit input controls and case-fact collection."""

from __future__ import annotations

import streamlit as st

from engine import (
    ENVIRONMENT_INPUTS,
    FACT_LABELS,
    OBSERVATION_FACTS_BY_GROUP,
    OBSERVATION_GROUPS,
    Fact,
)


def collect_facts(
    *,
    has_visual_media: bool,
    has_text_or_audio: bool,
) -> dict[str, Fact]:
    """Ask for explicit observations and normalize them for the rule engine."""

    st.caption(
        "Use Not sure whenever you cannot confirm a symptom. The system will ask for missing facts instead of guessing."
    )

    source_options = ["Direct examination"]
    if has_visual_media:
        source_options.append("Photo/video review")
    if has_text_or_audio:
        source_options.append("Text or user-reviewed audio")

    observation_source = st.selectbox(
        "Source for the symptom observations below",
        source_options,
        key="observation_source",
    )

    answers: dict[str, str] = {}
    observation_columns = st.columns(2)
    for column_index, column in enumerate(observation_columns):
        with column:
            for group in OBSERVATION_GROUPS:
                if group["column"] != column_index:
                    continue
                st.markdown(f"**{group['label']}**")
                for fact_key in OBSERVATION_FACTS_BY_GROUP[group["id"]]:
                    answers[fact_key] = st.segmented_control(
                        FACT_LABELS[fact_key],
                        ("Not sure", "Yes", "No"),
                        default="Not sure",
                        key=f"answer_{fact_key}",
                        width="stretch",
                    )

    st.markdown("#### Growing conditions")
    environment_columns = st.columns(len(ENVIRONMENT_INPUTS))
    selected_environment: list[tuple[dict, dict]] = []
    for item, column in zip(ENVIRONMENT_INPUTS, environment_columns):
        with column:
            selected_label = st.selectbox(
                item["label"],
                tuple(item["options"]),
                key=item["id"],
            )
        selected_environment.append((item, item["options"][selected_label]))

    facts: dict[str, Fact] = {}
    for key, answer in answers.items():
        value = True if answer == "Yes" else False if answer == "No" else None
        facts[key] = Fact(key=key, value=value, source=observation_source)

    for item, selection in selected_environment:
        source = selection.get("source", item["source"])
        for key, value in selection["facts"].items():
            facts[key] = Fact(key=key, value=value, source=source)

    return facts
