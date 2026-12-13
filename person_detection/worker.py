import json
import os
import sys
from multiprocessing import Process

import cv2
import numpy as np
import requests

from common import (OUTPUT_DIR, QUEUE, detect_people, draw_boxes,
                    get_channel, save_task)


def load_image(kind, source):
    if kind == "url":
        resp = requests.get(source, timeout=10)
        resp.raise_for_status()
        data = np.frombuffer(resp.content, np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    else:
        image = cv2.imread(source)
    if image is None:
        raise ValueError("cannot read image")
    return image


def handle(channel, method, properties, body):
    task = json.loads(body)
    task_id = task["id"]
    save_task(task_id, {"id": task_id, "status": "processing"})
    try:
        image = load_image(task["type"], task["source"])
        boxes = detect_people(image)
        out = os.path.join(OUTPUT_DIR, task_id + ".jpg")
        draw_boxes(image, boxes, out)
        result = {"id": task_id, "status": "done",
                  "people": len(boxes), "output": out}
    except Exception as e:
        result = {"id": task_id, "status": "error", "error": str(e)}
    save_task(task_id, result)
    channel.basic_ack(delivery_tag=method.delivery_tag)
    name = os.path.basename(task["source"].split("?")[0]) or task["source"]
    if result["status"] == "done":
        info = f"{result['people']} {people_word(result['people'])}"
    else:
        info = f"blad: {result['error']}"
    print(f"[{os.getpid()}] {name} -> {info} ({result['status']}, "
          f"id {task_id[:8]})", flush=True)


def people_word(n):
    """Polska odmiana: 1 osoba, 2-4 osoby, 5+ osob."""
    if n == 1:
        return "osoba"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "osoby"
    return "osob"


def run():
    cv2.setNumThreads(1)
    conn, channel = get_channel()
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE, on_message_callback=handle)
    print(f"[{os.getpid()}] worker started", flush=True)
    channel.start_consuming()


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    workers = [Process(target=run) for _ in range(count)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
