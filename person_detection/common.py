import json
import os

import cv2
import pika

QUEUE = "person_detection"

os.makedirs("tasks", exist_ok=True)
os.makedirs("uploads", exist_ok=True)
os.makedirs("output", exist_ok=True)


def connect():
    connection = pika.BlockingConnection(
        pika.ConnectionParameters("localhost", heartbeat=0))
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    return connection, channel


def save_task(task):
    with open(f"tasks/{task['id']}.json", "w") as f:
        json.dump(task, f)


def load_task(task_id):
    path = f"tasks/{task_id}.json"
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def detect_people(image):
    # na mniejszych zdjeciach nie wykrywa osob stojacych dalej
    scale = 1000 / max(image.shape[0], image.shape[1])
    resized = cv2.resize(image, None, fx=scale, fy=scale)

    boxes, weights = hog.detectMultiScale(
        resized, winStride=(8, 8), padding=(8, 8), scale=1.05)
    if len(boxes) == 0:
        return []

    # bez tego jedna osoba potrafi byc policzona 2 razy
    boxes = boxes.tolist()
    weights = weights.flatten().tolist()
    best = cv2.dnn.NMSBoxes(boxes, weights, 0.5, 0.3)

    people = []
    for i in best:
        x, y, w, h = boxes[i]
        people.append((int(x / scale), int(y / scale),
                       int(w / scale), int(h / scale)))
    return people


def draw_people(image, people, path):
    for x, y, w, h in people:
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.imwrite(path, image)
