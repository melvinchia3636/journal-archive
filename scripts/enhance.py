import os
from pathlib import Path

import cv2
import numpy as np


# =========================
# CONFIG
# =========================

INPUT_DIR = "./outputs"

OUTPUT_DIR = "./enhanced"

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =========================
# ENHANCEMENT PIPELINE
# =========================


def enhance_document(image):
    # =========================
    # GRAYSCALE
    # =========================

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # =========================
    # BACKGROUND NORMALIZATION
    # =========================

    background = cv2.GaussianBlur(
        gray,
        (101, 101),
        0,
    )

    flattened = cv2.divide(
        gray,
        background,
        scale=255,
    )

    # =========================
    # BLACKHAT / TOPHAT
    # =========================

    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (15, 15),
    )

    blackhat = cv2.morphologyEx(
        flattened,
        cv2.MORPH_BLACKHAT,
        kernel,
    )

    # =========================
    # THRESHOLD
    # =========================

    # slight contrast enhancement
    enhanced = cv2.normalize(
        flattened,
        None,
        0,
        255,
        cv2.NORM_MINMAX,
    )

    # mild denoise
    enhanced = cv2.bilateralFilter(
        enhanced,
        7,
        50,
        50,
    )

    _, binary = cv2.threshold(
        enhanced,
        180,
        255,
        cv2.THRESH_BINARY,
    )

    inverted = 255 - binary

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        inverted,
        connectivity=8,
    )

    clean = np.ones_like(binary) * 255

    MIN_COMPONENT_AREA = 50

    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]

        if area >= MIN_COMPONENT_AREA:
            clean[labels == i] = 0

    result = cv2.min(
        enhanced,
        binary,
    )

    return {
        "gray": gray,
        "binary": binary,
        "final": result,
    }


# =========================
# PROCESS LOOP
# =========================

image_paths = list(Path(INPUT_DIR).glob("*_warped.jpg"))

for image_path in image_paths:
    print(f"\nProcessing: {image_path.name}")

    image = cv2.imread(str(image_path))

    if image is None:
        print("Could not read image")

        continue

    results = enhance_document(image)

    stem = image_path.stem.replace("_warped", "")

    # =========================
    # SAVE STAGES
    # =========================

    cv2.imwrite(
        f"{OUTPUT_DIR}/{stem}_5_final.jpg",
        results["final"],
    )

    print("Saved enhancement pipeline")


print("\nDone.")
