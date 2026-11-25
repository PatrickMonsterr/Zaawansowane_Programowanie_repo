import cv2
import numpy as np
from pathlib import Path

from config import (
    OUTPUT_DIR,
    DNN_MODEL_PB,
    DNN_MODEL_PBTXT,
    DNN_CONF_THRESHOLD,
    DNN_NMS_THRESHOLD,
    DNN_INPUT_SIZE,
    PERSON_CLASS_ID,
)

_net = None


def _get_net():
    global _net
    if _net is None:
        if not DNN_MODEL_PB.exists() or not DNN_MODEL_PBTXT.exists():
            raise FileNotFoundError(
                "DNN model files not found: "
                f"{DNN_MODEL_PB}, {DNN_MODEL_PBTXT}. "
                "Run download_model.py first."
            )
        _net = cv2.dnn.readNetFromTensorflow(
            str(DNN_MODEL_PB), str(DNN_MODEL_PBTXT)
        )
    return _net


def _non_max_suppression(boxes, confidences, conf_thresh, nms_thresh):
    if len(boxes) == 0:
        return []
    indices = cv2.dnn.NMSBoxes(boxes, confidences, conf_thresh, nms_thresh)
    if len(indices) == 0:
        return []
    return [i for i in indices.flatten()]


def detect_people(image_path):
    """Detect people on an image file using SSD MobileNet DNN.
    Returns list of (x1, y1, x2, y2) boxes."""
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Cannot read image: {image_path}")
    return _detect_people_in_image(image)


def _detect_people_in_image(image):
    h, w = image.shape[:2]
    net = _get_net()
    blob = cv2.dnn.blobFromImage(
        image, size=(DNN_INPUT_SIZE, DNN_INPUT_SIZE), swapRB=True, crop=False
    )
    net.setInput(blob)
    detections = net.forward()

    boxes = []
    confidences = []
    for i in range(detections.shape[2]):
        confidence = float(detections[0, 0, i, 2])
        if confidence < DNN_CONF_THRESHOLD:
            continue
        class_id = int(detections[0, 0, i, 1])
        if class_id != PERSON_CLASS_ID:
            continue
        box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
        x1, y1, x2, y2 = box.astype(int)
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(w, x2)
        y2 = min(h, y2)
        if x2 <= x1 or y2 <= y1:
            continue
        boxes.append([x1, y1, x2, y2])
        confidences.append(confidence)

    keep = _non_max_suppression(
        boxes, confidences, DNN_CONF_THRESHOLD, DNN_NMS_THRESHOLD
    )
    return [tuple(int(v) for v in boxes[i]) for i in keep]


def annotate_and_save(image_path, output_path, boxes):
    """Draw rectangles around detected people and save the annotated image."""
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Cannot read image: {image_path}")
    for (x1, y1, x2, y2) in boxes:
        cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(
        image,
        f"Persons: {len(boxes)}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0, 255, 0),
        2,
    )
    success = cv2.imwrite(str(output_path), image)
    if not success:
        raise IOError(f"Cannot write annotated image: {output_path}")
    return len(boxes)


def detect_and_annotate(image_path, output_path):
    boxes = detect_people(image_path)
    return annotate_and_save(image_path, output_path, boxes), boxes
