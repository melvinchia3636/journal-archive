import os
import cv2
import numpy as np
from ultralytics import YOLO


MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "models", "cropping.pt")
CONFIDENCE = 0.5
POINT_RADIUS = 30

_model = None


def get_model():
    global _model
    if _model is None:
        _model = YOLO(MODEL_PATH)
    return _model


def detect_quad(image):
    model = get_model()
    results = model.predict(source=image, conf=CONFIDENCE, verbose=False, max_det=1)
    result = results[0]
    if result.masks is None:
        return None
    polygons = result.masks.xy
    if len(polygons) == 0:
        return None
    polygon = max(polygons, key=lambda p: cv2.contourArea(p.astype(np.float32)))
    contour = polygon.astype(np.int32)
    return get_quad_from_mask(contour)


def order_points(pts):
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def four_point_transform(image, pts):
    rect = order_points(pts)
    (tl, tr, br, bl) = rect
    width_a = np.linalg.norm(br - bl)
    width_b = np.linalg.norm(tr - tl)
    max_width = max(int(width_a), int(width_b))
    height_a = np.linalg.norm(tr - br)
    height_b = np.linalg.norm(tl - bl)
    max_height = max(int(height_a), int(height_b))
    dst = np.array(
        [[0, 0], [max_width - 1, 0], [max_width - 1, max_height - 1], [0, max_height - 1]],
        dtype="float32",
    )
    matrix = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, matrix, (max_width, max_height))
    return warped


def get_quad_from_mask(contour):
    hull = cv2.convexHull(contour)
    pts = hull.reshape(-1, 2)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).reshape(-1)
    top_left = pts[np.argmin(s)]
    bottom_right = pts[np.argmax(s)]
    top_right = pts[np.argmin(diff)]
    bottom_left = pts[np.argmax(diff)]
    quad = np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)
    return quad


def quad_to_list(quad):
    return [quad[0].tolist(), quad[1].tolist(), quad[2].tolist(), quad[3].tolist()]


def list_to_quad(lst):
    return np.array(lst, dtype=np.float32)
