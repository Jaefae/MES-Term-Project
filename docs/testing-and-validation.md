# Testing and validation

The automated suite checks the knowledge-base schema, rule matching, clarification behavior, confidence-score arithmetic, Streamlit input/result flows, and evidence-source attribution. Source-linked symptom-pattern fixtures act as regression examples for all 13 rules.

The fixtures are illustrative scenarios based on public Extension descriptions. They are not a collection of observed plants, an independent expert review, or a diagnostic accuracy study. The app has no validated sensitivity, specificity, accuracy, or calibrated probability score. Its displayed confidence values are initial team estimates and must not be presented as disease probabilities.

Before claiming diagnostic performance, collect a representative case set with plant-diagnostic confirmation. Record the observed facts before looking at the label, keep cases from the same plant or garden in one partition, and report per-condition precision, recall, and F1 along with confusion counts. Assess confidence calibration separately on held-out cases. Also test photo, video, and microphone playback in supported browsers; the automated app tests use synthetic upload fixtures and do not validate real-device capture or browser media codecs.
