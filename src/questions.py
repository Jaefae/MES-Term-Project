"""Streamlit input controls and case-fact collection."""

from __future__ import annotations

from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps

from engine import (
    ENVIRONMENT_INPUTS,
    FACT_LABELS,
    KNOWLEDGE,
    OBSERVATION_FACT_KEYS,
    OBSERVATION_FACTS_BY_GROUP,
    OBSERVATION_GROUPS,
    Fact,
)

SRC_DIR = Path(__file__).parent
PICTURES_PER_ROW = 3
PICTURE_SIZE = (800, 600)


def _reference_picture(relative_path: str) -> Image.Image:
    """Pad a photo to a common shape, without cropping, so each row lines up."""

    with Image.open(SRC_DIR / relative_path) as picture:
        return ImageOps.pad(picture.convert("RGB"), PICTURE_SIZE, color="#fffefa")


def _observation_control(fact_key: str) -> str:
    return st.segmented_control(
        FACT_LABELS[fact_key],
        ("Not sure", "Yes", "No"),
        default="Not sure",
        key=f"answer_{fact_key}",
        width="stretch",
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
    picture_keys = tuple(
        key for key in OBSERVATION_FACT_KEYS if "image" in KNOWLEDGE["facts"][key]
    )
    observation_columns = st.columns(2)
    for column_index, column in enumerate(observation_columns):
        with column:
            for group in OBSERVATION_GROUPS:
                if group["column"] != column_index:
                    continue
                text_keys = [
                    key
                    for key in OBSERVATION_FACTS_BY_GROUP[group["id"]]
                    if key not in picture_keys
                ]
                if not text_keys:
                    continue
                st.markdown(f"**{group['label']}**")
                for fact_key in text_keys:
                    answers[fact_key] = _observation_control(fact_key)

    st.markdown("#### Visual conditions")
    st.caption("Compare each reference photo with your plant. These are examples, not your uploads.")
    for row_start in range(0, len(picture_keys), PICTURES_PER_ROW):
        row_keys = picture_keys[row_start : row_start + PICTURES_PER_ROW]
        for fact_key, column in zip(row_keys, st.columns(PICTURES_PER_ROW)):
            definition = KNOWLEDGE["facts"][fact_key]
            with column:
                st.image(_reference_picture(definition["image"]), width="stretch")
                answers[fact_key] = _observation_control(fact_key)
                st.caption(
                    f"{definition['image_credit']}. "
                    f"[Source]({definition['image_source']}) · "
                    f"[License]({definition['image_license']})"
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
