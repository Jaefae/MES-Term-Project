"""Presentation helpers for uploaded evidence and inference results."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import streamlit as st

from engine import ENVIRONMENT_INPUTS, FACT_LABELS, SOURCES, Fact, InferenceResult, RuleMatch


def render_media(
    images: Sequence[Any],
    video: Any | None,
    audio: Any | None,
) -> None:
    """Preview user-provided media without implying automatic recognition."""

    if not images and video is None and audio is None:
        return

    with st.expander("Preview the evidence you added", expanded=True):
        for image in images:
            st.image(image, caption=image.name, width="stretch")
        if video is not None:
            st.caption(f"Video: {video.name}")
            st.video(video)
        if audio is not None:
            st.caption("Recorded audio note")
            st.audio(audio)


def _render_support(match: RuleMatch, facts: dict[str, Fact]) -> None:
    if match.supporting_facts:
        st.markdown("**Supporting observations**")
        for key in match.supporting_facts:
            fact = facts[key]
            st.markdown(f"- {FACT_LABELS[key]} _(source: {fact.source})_")


def _render_sources(match: RuleMatch) -> None:
    if not match.rule.sources:
        return

    st.markdown("**Extension references**")
    for source_id in match.rule.sources:
        source = SOURCES[source_id]
        author_note = f" Authors: {source.authors}." if source.authors else ""
        st.markdown(
            f"- [{source.title}]({source.url}) — {source.publisher}. "
            f"{author_note}"
        )


def _render_evidence_score(match: RuleMatch) -> None:
    confirmed = len(match.supporting_facts)
    total = len(match.rule.conditions)
    st.markdown(f"**Pattern evidence: {confirmed} of {total} required observations confirmed**")


def _render_confidence(match: RuleMatch, facts: dict[str, Fact]) -> None:
    st.markdown(f"**Rule confidence score: {match.confidence_score}/100**")
    st.caption(
        f"{match.rule.confidence_basis} This is a team-assigned rule estimate, "
        "not a statistically calibrated probability of a diagnosis."
    )
    if match.confidence_score < 60:
        st.warning(
            "This is a low-support suggestion. Confirm additional signs or seek local "
            "Extension guidance before acting on it."
        )
    if match.supporting_context:
        st.markdown("**Context that adjusts this estimate**")
        for modifier in match.rule.confidence_modifiers:
            key = modifier["fact"]
            if key not in match.supporting_context:
                continue
            st.markdown(
                f"- {FACT_LABELS[key]} _(source: {facts[key].source}; "
                f"{modifier['adjustment']:+d} points — {modifier['rationale']})_"
            )


def _render_rule(match: RuleMatch, facts: dict[str, Fact]) -> None:
    st.markdown(f"#### {match.rule.diagnosis}")
    _render_confidence(match, facts)
    _render_evidence_score(match)
    st.caption(f"Matched team rule {match.rule.rule_id}.")
    _render_support(match, facts)
    st.markdown("**Suggested next steps**")
    for recommendation in match.rule.recommendations:
        st.markdown(f"- {recommendation}")
    _render_sources(match)


def _render_environment_context(facts: dict[str, Fact]) -> None:
    reported: list[tuple[str, str, str]] = []
    for item in ENVIRONMENT_INPUTS:
        for option_label, option in item["options"].items():
            if all(
                facts[key].value is value
                for key, value in option["facts"].items()
            ):
                if option_label.lower() != "not sure":
                    source = next(iter(option["facts"]))
                    reported.append((item["label"], option_label, facts[source].source))
                break

    if reported:
        st.markdown("**Growing conditions reported**")
        for label, value, source in reported:
            st.markdown(f"- {label}: {value} _(source: {source})_")


def render_inference(result: InferenceResult, facts: dict[str, Fact]) -> None:
    """Show complete matches, missing facts, or why the current case is unresolved."""

    st.markdown("### What the rules found")
    _render_environment_context(facts)

    if result.matches:
        st.success(
            f"{len(result.matches)} rule{'s' if len(result.matches) != 1 else ''} "
            "matched the observations you confirmed."
        )
        for match in result.matches:
            with st.container(border=True):
                _render_rule(match, facts)
        st.caption(
            "A rule match is a screening suggestion. Similar symptoms can have different causes; "
            "use the observations and next steps as a starting point."
        )
        return

    if result.observed_fact_count == 0:
        st.info(
            "No rule can be evaluated yet. Mark relevant symptoms as Yes or No and report "
            "soil moisture or recent weather when known."
        )
        return

    if result.candidates:
        st.info(
            "No diagnosis rule is fully supported yet. These patterns have some supporting "
            "observations and need the missing facts below."
        )
        for candidate in result.candidates[:3]:
            with st.expander(
                f"Check this pattern: {candidate.rule.diagnosis} "
                f"· {candidate.evidence_coverage_percent}% of conditions confirmed"
            ):
                _render_evidence_score(candidate)
                _render_support(candidate, facts)
                st.markdown("**Follow-up observations needed**")
                for key in candidate.missing_facts:
                    st.markdown(f"- {FACT_LABELS[key]}")
                _render_sources(candidate)
        st.caption("Update the answers above and run the assessment again.")
        return

    st.warning(
        "The current answers do not complete any rule pattern. Review the observations or "
        "add more detail, then run the assessment again."
    )
    if result.rejected:
        st.markdown("**Closest patterns ruled out by a reported observation**")
        for rejected in result.rejected[:3]:
            conflicts = ", ".join(FACT_LABELS[key] for key in rejected.contradicting_facts)
            st.markdown(f"- {rejected.rule.diagnosis}: reported evidence conflicts on {conflicts}.")
