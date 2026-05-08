import os
import re
from pathlib import Path

import cv2
import ollama


# =========================
# CONFIG
# =========================

INPUT_DIR = "./enhanced"

MODEL = "minicpm-v"

TOP_CROP_HEIGHT = 150

DEBUG = True


# =========================
# HELPERS
# =========================


def crop_date_region(image):
    """
    Crop only the top-left date area.
    """

    h, w = image.shape[:2]

    crop = image[
        0:TOP_CROP_HEIGHT,
        0 : int(w * 0.7),
    ]

    return crop


def preprocess_for_vlm(image):
    """
    Mild preprocessing only.
    Keep handwriting natural.
    """

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY,
    )

    # slight contrast normalize
    normalized = cv2.normalize(
        gray,
        None,
        0,
        255,
        cv2.NORM_MINMAX,
    )

    # mild denoise
    cleaned = cv2.bilateralFilter(
        normalized,
        5,
        30,
        30,
    )

    return cleaned


def extract_date(text):
    """
    Parse date from VLM output.
    """

    text = text.upper()

    # remove weird chars
    text = re.sub(
        r"[^A-Z0-9 ]",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    ).strip()

    # 12 APR 2026
    match = re.search(
        r"(\d{1,2})\s*([A-Z]{3})\s*(20\d{2})",
        text,
    )

    if not match:
        return None

    day = int(match.group(1))

    month = match.group(2)

    year = int(match.group(3))

    MONTHS = {
        "JAN": "01",
        "FEB": "02",
        "MAR": "03",
        "APR": "04",
        "MAY": "05",
        "JUN": "06",
        "JUL": "07",
        "AUG": "08",
        "SEP": "09",
        "OCT": "10",
        "NOV": "11",
        "DEC": "12",
    }

    if month not in MONTHS:
        return None

    if not (1 <= day <= 31):
        return None

    return f"{year}-{MONTHS[month]}-{day:02d}"


# =========================
# MAIN
# =========================

image_paths = sorted(Path(INPUT_DIR).glob("*_final.jpg"))

last_predicted = None

for image_path in image_paths:
    image = cv2.imread(str(image_path))

    if image is None:
        print("Could not read image")

        continue

    # =========================
    # DATE CROP
    # =========================

    crop = crop_date_region(image)

    processed = preprocess_for_vlm(crop)

    temp_path = "temp_date_crop.jpg"

    cv2.imwrite(temp_path, processed)

    if DEBUG:
        debug_path = f"./debug_{image_path.stem}.jpg"

        cv2.imwrite(debug_path, processed)

    # =========================
    # VLM INFERENCE
    # =========================

    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": """
Extract ONLY the date at the top left corner from this notebook image.

Rules:
- Ignore all other text.
- Return only the date. If no date is found, return N/A.
- DO NOT return any text other then the parsed date or N/A.
- Given that the last predicted data is {last_predicted}, the date in this current page should be greater than or equal to the last predicted date. If not, return N/A.
- Format must be:
DD MMM YYYY

Example:
12 APR 2026
""",
                "images": [temp_path],
            }
        ],
    )

    output = response["message"]["content"]

    # =========================
    # PARSE
    # =========================

    parsed = extract_date(output)

    if parsed:
        print(f"Raw Output: {output}")
        print(f"Parsed Date: {parsed}")
        last_predicted = parsed

    else:
        print("Could not parse date")


print("\nDone.")
