"""Streamlit input controls and case-fact collection."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
import re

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
    media_names: Sequence[str] = (),
) -> dict[str, Fact]:
    """Ask for explicit observations and normalize them for the rule engine."""

    st.caption(
        "Use Not sure whenever you cannot confirm a symptom. The system will ask for missing facts instead of guessing."
    )

    source_options = ["Direct examination"]
    if has_visual_media:
        safe_names = [
            re.sub(r"[^A-Za-z0-9 ._-]", "_", Path(name).name)[:80]
            for name in media_names[:3]
        ]
        names = ", ".join(safe_names)
        if len(media_names) > 3:
            names += f", and {len(media_names) - 3} more"
        source_options.append(f"Uploaded photo/video review ({names or 'media added'})")
    if has_text_or_audio:
        source_options.append("Written notes or user-reviewed audio")

    answers: dict[str, str] = {}
    observation_sources: dict[str, str] = {}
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
                st.markdown(f"**{group['label']}**")
                observation_sources[group["id"]] = st.selectbox(
                    f"Evidence source for {group['label'].lower()}",
                    source_options,
                    key=f"source_{group['id']}",
                )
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
        group_id = KNOWLEDGE["facts"][key]["group"]
        facts[key] = Fact(
            key=key,
            value=value,
            source=observation_sources[group_id],
        )

    for item, selection in selected_environment:
        source = selection.get("source", item["source"])
        for key, value in selection["facts"].items():
            facts[key] = Fact(key=key, value=value, source=source)

    return facts
