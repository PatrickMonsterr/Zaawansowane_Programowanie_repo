import json
import os

import cv2
import pika

RABBIT_HOST = os.getenv("RABBIT_HOST", "localhost")
QUEUE = "person_detection"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
TASKS_DIR = os.path.join(BASE_DIR, "tasks")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

for d in (UPLOAD_DIR, TASKS_DIR, OUTPUT_DIR):
    os.makedirs(d, exist_ok=True)


def get_channel():
    conn = pika.BlockingConnection(pika.ConnectionParameters(RABBIT_HOST))
    channel = conn.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    return conn, channel


def save_task(task_id, data):
    path = os.path.join(TASKS_DIR, task_id + ".json")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def load_task(task_id):
    path = os.path.join(TASKS_DIR, task_id + ".json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


# Gotowy model: HOG + SVM do wykrywania ludzi wbudowany w OpenCV
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def detect_people(image):
    """Zwraca liste prostokatow (x, y, w, h) z wykrytymi osobami."""
    scale = 1000 / max(image.shape[:2])
    small = cv2.resize(image, None, fx=scale, fy=scale)
    boxes, weights = hog.detectMultiScale(
        small, winStride=(8, 8), padding=(8, 8), scale=1.05)
    if len(boxes) == 0:
        return []
    # usuniecie nakladajacych sie prostokatow (non-maximum suppression)
    keep = cv2.dnn.NMSBoxes(
        [list(map(int, b)) for b in boxes],
        [float(w) for w in weights.ravel()], 0.5, 0.3)
    keep = [int(i) for i in (keep.ravel() if len(keep) else [])]
    return [[int(v / scale) for v in boxes[i]] for i in keep]


def draw_boxes(image, boxes, path):
    for x, y, w, h in boxes:
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.imwrite(path, image)
