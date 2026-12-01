# Tomato Tender

[Open Tomato Tender](https://tomatoteam.streamlit.app/)

Tomato Tender is a multimedia, rule-based expert-system prototype for helping home gardeners investigate common tomato problems. It combines user-confirmed observations with a YAML knowledge base and returns sourced screening suggestions.

## Run locally

Requirements: Python 3.13 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv run --python 3.13 streamlit run src/app.py
```

For the automated checks:

```bash
uv run --python 3.13 python -m unittest discover -s tests -v
```

## How the app works

1. Users may add plant photos, a short video, a spoken note, and text notes. Media is previewed in the app.
2. Users confirm symptoms themselves using Yes, No, or Not sure. Evidence source is selected for each symptom group, so a result records whether observations came from direct examination, uploaded media review, or written/audio notes.
3. The app combines observations with soil moisture, recent weather, watering consistency, and direct-sunlight answers.
4. The inference engine applies the rules in `src/knowledge.yaml`. It displays matching patterns, remaining questions, supporting observations, confidence estimates, and extension references.

The knowledge base covers early blight, Septoria leaf spot, late blight, possible Fusarium wilt, blossom-end rot, possible nitrogen deficiency, under- and overwatering, hornworm damage, temperature-related blossom drop, spider mite damage, bacterial spot, and sunscald.

## Confidence scores

Each rule has a team-assigned score from 0 to 100. Context facts can adjust a rule's score when the knowledge base gives a sourced reason. The score represents the team's initial estimate of how specifically a rule's pattern supports a suggestion. It is not a probability and has not been statistically calibrated. The app separately shows how many required observations were confirmed.

## Code layout

- `src/app.py` connects the Streamlit interface, multimedia previews, questionnaire, inference engine, and result page.
- `src/questions.py` builds observation and growing-condition inputs from the YAML data and attaches an evidence source to each symptom group.
- `src/knowledge.yaml` stores facts, input options, rules, team-assigned confidence scores, image credits, and extension references.
- `src/knowledge_base.py` checks schema consistency, required citations, confidence metadata, and reference-image files before loading the data.
- `src/engine.py` performs deterministic matching and applies any declared context adjustments.
- `src/presenter.py` displays media, reported context, supporting facts, confidence explanations, and sources.
- `tests/fixtures/reference_cases.yaml` contains source-linked regression examples for the 13 rules.
- `docs/testing-and-validation.md` describes the limits of the automated and source-derived evaluation.

## Limits

- The app only assesses tomato plants.
- Photos and video help the user inspect the plant; the software does not automatically detect or segment symptoms.
- Audio can be recorded and played back, but speech recognition is not built in. Users can type a transcript or summary.
- Free-text notes remain case context; only structured, user-confirmed facts are used by the inference rules.
- Similar symptoms can have different causes. The recommendations are screening guidance and do not replace a plant diagnostic clinic or local Extension service.
- The project has no expert-labeled field dataset, so diagnostic accuracy and confidence calibration have not been established. See `docs/testing-and-validation.md`.
