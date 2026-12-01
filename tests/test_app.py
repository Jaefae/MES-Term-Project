"""End-to-end Streamlit checks for the main case-entry and result paths."""

from __future__ import annotations

import base64
import io
import sys
import wave
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))


def tiny_wav() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\x00\x00" * 80)
    return output.getvalue()


def app_text(app: AppTest) -> str:
    rendered: list[str] = []
    for element in app._tree:
        for attribute in ("value", "label"):
            text = getattr(element, attribute, None)
            if text is not None:
                rendered.append(str(text))
    return "\n".join(rendered)


class AppFlowTests(unittest.TestCase):
    def make_app(self) -> AppTest:
        app = AppTest.from_file(str(ROOT_DIR / "src" / "app.py")).run()
        self.assertFalse(app.exception)
        return app

    def set_answer(self, app: AppTest, label: str, value: str) -> None:
        answer = next(group for group in app.button_group if group.label == label)
        answer.set_value(value)

    def set_select(self, app: AppTest, label: str, value: str) -> None:
        select = next(widget for widget in app.selectbox if widget.label == label)
        select.select(value)

    def submit(self, app: AppTest) -> None:
        app.button[0].click().run()
        self.assertFalse(app.exception)

    def test_page_loads_with_all_case_inputs(self) -> None:
        app = self.make_app()

        self.assertEqual(len(app.file_uploader), 2)
        self.assertEqual(len(app.audio_input), 1)
        self.assertEqual(len(app.button_group), 16)
        self.assertEqual(len(app.selectbox), 8)
        labels = {item.label for item in app.selectbox}
        self.assertIn("Plant type", labels)
        self.assertIn("Evidence source for leaves, fruit, and leaf spots", labels)
        self.assertIn("Current soil moisture", labels)
        self.assertIn("Watering consistency", labels)
        self.assertIn("Sun exposure on affected fruit", labels)
        self.assertIn("Tomato Tender", app_text(app))
        self.assertIn("13 tomato rules", app_text(app))

    def test_confirmed_symptom_produces_explained_rule_match(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Lower leaves have brown spots with rings", "Yes")
        self.set_select(app, "Watering consistency", "Often dries out or swings between dry and wet")
        self.set_select(app, "Sun exposure on affected fruit", "Exposed to direct sun")
        app.text_area[0].set_value("The spots started on the lower leaves last week.")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible early blight", rendered)
        self.assertIn("Lower leaves have brown spots with rings", rendered)
        self.assertIn("Remove affected leaves.", rendered)
        self.assertIn("Rule confidence score: 58/100", rendered)
        self.assertIn("low-support suggestion", rendered)
        self.assertIn("Watering consistency: Often dries out or swings between dry and wet", rendered)
        self.assertIn("Sun exposure on affected fruit: Exposed to direct sun", rendered)
        self.assertIn("The spots started on the lower leaves last week.", rendered)

    def test_incomplete_case_requests_the_missing_fact(self) -> None:
        app = self.make_app()
        self.set_answer(app, "The plant is wilting", "Yes")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("No diagnosis rule is fully supported yet", rendered)
        self.assertIn("Possible underwatering", rendered)
        self.assertIn("The soil is dry", rendered)
        self.assertIn("50% of conditions confirmed", rendered)

    def test_soil_moisture_selects_the_overwatering_rule(self) -> None:
        app = self.make_app()
        self.set_answer(app, "The plant is wilting", "Yes")
        self.set_select(app, "Current soil moisture", "Soggy")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible overwatering", rendered)
        self.assertIn("Water less often and allow the soil to drain.", rendered)

    def test_other_plant_type_shows_supported_scope_message(self) -> None:
        app = self.make_app()
        app.selectbox[0].select("Other / not sure")

        self.submit(app)

        self.assertIn("current rules cover tomato plants", app_text(app))
        self.assertNotIn("What the rules found", app_text(app))

    def test_photo_video_and_audio_inputs_render_and_keep_source(self) -> None:
        app = self.make_app()
        reference_image_count = len(app.get("image"))
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScL+AAAAAElFTkSuQmCC"
        )
        app.file_uploader[0].set_value(("leaf.png", png, "image/png"))
        app.file_uploader[1].set_value(("plant.mp4", b"generated video fixture", "video/mp4"))
        app.audio_input[0].set_value(("note.wav", tiny_wav(), "audio/wav"))
        app.run()
        self.assertFalse(app.exception)

        source_select = next(
            widget for widget in app.selectbox
            if widget.label == "Evidence source for leaves, fruit, and leaf spots"
        )
        self.assertIn("Uploaded photo/video review (leaf.png, plant.mp4)", source_select.options)
        self.assertIn("Written notes or user-reviewed audio", source_select.options)
        image_count = len(app.get("image"))
        self.assertEqual(image_count, reference_image_count + 1)
        self.assertTrue(app.get("video"))
        self.assertTrue(app.get("audio"))

        source_select.select("Uploaded photo/video review (leaf.png, plant.mp4)")
        self.set_answer(app, "Lower leaves have brown spots with rings", "Yes")
        self.set_select(
            app,
            "Evidence source for whole plant and weather",
            "Written notes or user-reviewed audio",
        )
        self.set_answer(app, "The plant is wilting", "Yes")
        self.set_select(app, "Current soil moisture", "Dry")
        self.submit(app)

        rendered = app_text(app)
        self.assertIn("source: Uploaded photo/video review (leaf.png, plant.mp4)", rendered)
        self.assertIn("source: Written notes or user-reviewed audio", rendered)

    def test_spider_mite_rule_uses_new_observations_and_source(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Leaves show fine pale speckles (stippling)", "Yes")
        self.set_answer(app, "Fine webbing appears on leaves or stems", "Yes")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible spider mite damage", rendered)
        self.assertIn("Rule confidence score: 74/100", rendered)
        self.assertIn("Pattern evidence: 2 of 2 required observations confirmed", rendered)
        self.assertIn("Colorado State University Extension", rendered)
        self.assertIn("Rinse foliage with a strong stream of water", rendered)

    def test_bacterial_spot_rule_uses_both_leaf_mark_observations(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Leaves have small dark spots that looked water-soaked at first", "Yes")
        self.set_answer(app, "The leaf spots have yellow halos", "Yes")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible bacterial spot", rendered)
        self.assertIn("University of Minnesota Extension", rendered)
        self.assertIn("avoid handling plants while foliage is wet", rendered)

    def test_hornworm_rule_uses_confirmed_caterpillar_instead_of_droppings(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Leaves have large chewed areas", "Yes")
        self.set_answer(app, "A large caterpillar with a horn and pale side markings is present", "Yes")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible hornworm damage", rendered)
        self.assertIn("Rule confidence score: 76/100", rendered)
        self.assertIn("Tomato hornworms in home gardens", rendered)

    def test_sunscald_uses_the_visual_sign_and_reported_sunlight(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Fruit has a pale, papery patch on the side facing the sun", "Yes")
        self.set_select(app, "Sun exposure on affected fruit", "Exposed to direct sun")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible sunscald", rendered)
        self.assertIn("Rule confidence score: 74/100", rendered)
        self.assertIn("Sun exposure on affected fruit: Exposed to direct sun", rendered)

    def test_heat_related_blossom_drop_uses_a_specific_heat_observation(self) -> None:
        app = self.make_app()
        self.set_answer(app, "Flowers are dropping", "Yes")
        self.set_answer(app, "The plant has experienced sustained high temperatures", "Yes")

        self.submit(app)

        rendered = app_text(app)
        self.assertIn("Possible heat-related blossom drop", rendered)
        self.assertIn("How excessive heat affects the vegetable garden", rendered)


if __name__ == "__main__":
    unittest.main()
