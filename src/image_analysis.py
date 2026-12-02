
from PIL import Image
from collections import deque
import streamlit as st


# resize the image so we have less pixels to go through
def prepare_image(image_file):
    image_file.seek(0)

    with Image.open(image_file) as original_image:
        image = original_image.convert("RGB")

    image_file.seek(0)
    image.thumbnail((400, 400))

    # hsv makes it easier to separate colors
    image = image.convert("HSV")

    return image


# go through the image and separate pixels by color
def classify_pixels(image):
    width, height = image.size
    pixels = image.load()

    green_pixel_count = 0
    yellow_pixel_count = 0
    brown_pixel_count = 0

    pale_pixels = set()

    for y in range(height):
        for x in range(width):

            hue, saturation, brightness = pixels[x, y]

            # check for brown pixels
            if 8 <= hue <= 40 and saturation > 65 and 35 < brightness < 150:
                brown_pixel_count += 1

            # check for pale yellow or pale green pixels
            elif 25 <= hue <= 115 and 25 <= saturation <= 100 and brightness > 170:
                pale_pixels.add((x, y))

            # check for yellow pixels
            elif 25 <= hue <= 48 and saturation > 65 and brightness >= 150:
                yellow_pixel_count += 1

            # check for green pixels
            elif 49 <= hue <= 115 and saturation > 50 and brightness > 40:
                green_pixel_count += 1

    # only count pixels that match the colors we are looking for
    plant_color_pixel_count = (
        green_pixel_count
        + yellow_pixel_count
        + brown_pixel_count
        + len(pale_pixels)
    )

    return {
        "green_pixel_count": green_pixel_count,
        "yellow_pixel_count": yellow_pixel_count,
        "brown_pixel_count": brown_pixel_count,
        "plant_color_pixel_count": plant_color_pixel_count,
        "pale_pixels": pale_pixels
    }


# find small groups of pale pixels that are touching
def count_small_clusters(pale_pixels):
    visited_pixels = set()
    small_cluster_count = 0

    for starting_pixel in pale_pixels:

        # skip pixels we already checked
        if starting_pixel in visited_pixels:
            continue

        pixels_to_check = deque()
        pixels_to_check.append(starting_pixel)
        visited_pixels.add(starting_pixel)

        cluster_size = 0

        # keep checking neighboring pixels until the group ends
        while pixels_to_check:

            current_pixel = pixels_to_check.popleft()
            x, y = current_pixel

            cluster_size += 1

            neighboring_pixels = [
                (x + 1, y),
                (x - 1, y),
                (x, y + 1),
                (x, y - 1)
            ]

            for neighboring_pixel in neighboring_pixels:

                if neighboring_pixel in pale_pixels:
                    if neighboring_pixel not in visited_pixels:

                        visited_pixels.add(neighboring_pixel)
                        pixels_to_check.append(neighboring_pixel)

        # only count small groups since we are looking for speckles
        if 2 <= cluster_size <= 30:
            small_cluster_count += 1

    return small_cluster_count


# use the colors and small clusters to suggest symptoms
def analyze_image(image_file):
    suggestions = {}

    image = prepare_image(image_file)
    color_information = classify_pixels(image)

    total_pixel_count = image.width * image.height
    plant_color_pixel_count = color_information["plant_color_pixel_count"]

    # skip the image if there arent enough plant-like colors
    if plant_color_pixel_count < total_pixel_count * 0.15:
        return suggestions

    yellow_pixel_count = color_information["yellow_pixel_count"]
    brown_pixel_count = color_information["brown_pixel_count"]
    green_pixel_count = color_information["green_pixel_count"]

    # calculate the percentage of each color
    yellow_percentage = (
        yellow_pixel_count / plant_color_pixel_count
    ) * 100

    brown_percentage = (
        brown_pixel_count / plant_color_pixel_count
    ) * 100

    green_percentage = (
        green_pixel_count / plant_color_pixel_count
    ) * 100

    # check for yellowing without much brown discoloration
    if yellow_percentage >= 30 and brown_percentage <= 3:

        suggestions["lower_yellow_no_spots"] = (
            "Your photo shows noticeable yellowing with little "
            "brown discoloration. Check if the affected leaves "
            "are near the bottom of your plant and have no visible spots."
        )

    # check for small pale spots on the leaves
    pale_pixels = color_information["pale_pixels"]
    small_cluster_count = count_small_clusters(pale_pixels)

    if small_cluster_count >= 175 and green_percentage >= 30:

        suggestions["leaf_stippling"] = (
            "Your photo appears to show small, light-colored "
            "specks on the leaves. Check for this pattern "
            "when answering the leaf stippling question."
        )

    return suggestions


# go through every uploaded photo and combine the suggestions
def analyze_uploaded_images(image_files):
    all_suggestions = {}

    for image_file in image_files:

        try:
            image_suggestions = analyze_image(image_file)

            # avoid showing the same suggestion more than once
            for symptom in image_suggestions:

                if symptom not in all_suggestions:
                    all_suggestions[symptom] = image_suggestions[symptom]

        except (OSError, ValueError):
            # skip photos that cant be opened
            continue

        finally:
            image_file.seek(0)

    return all_suggestions


# show the suggestions above the existing questionnaire
def show_image_suggestions(image_files):

    # dont show this section if no photos were uploaded
    if not image_files:
        return

    suggestions = analyze_uploaded_images(image_files)

    with st.container(border=True):

        st.markdown("#### Photo analysis")
        # disclaimer
        st.caption("For best results, upload a clear, close-up photo of an individual leaf in good lighting with minimal background distractions.")

        if not suggestions:
            st.write(
                "No clear signs of yellowing or stippling were detected. "
                "Continue with the questionnaire to check for other symptoms."
            )
            return

        st.write(
            "Based on your uploaded photos, you may want "
            "to check for the following symptoms."
        )

        if "lower_yellow_no_spots" in suggestions:

            st.markdown("**Yellow lower leaves without spots**")
            st.markdown(":green[Suggested answer: Yes]")
            st.write(suggestions["lower_yellow_no_spots"])

        if "leaf_stippling" in suggestions:

            st.markdown("**Leaf stippling**")
            st.markdown(":green[Suggested answer: Yes]")
            st.write(suggestions["leaf_stippling"])

        st.caption(
            "These suggestions are based on basic photo analysis. "
            "Please confirm the symptoms in the questionnaire below."
        )
