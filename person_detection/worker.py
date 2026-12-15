import json
import os
import sys
from multiprocessing import Process

import cv2
import numpy as np
import requests

from common import QUEUE, connect, detect_people, draw_people, save_task


def load_image(source_type, source):
    if source_type == "url":
        response = requests.get(source, timeout=10)
        data = np.frombuffer(response.content, np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    return cv2.imread(source)


def on_message(channel, method, properties, body):
    task = json.loads(body)
    task_id = task["id"]
    save_task({"id": task_id, "status": "processing"})

    try:
        image = load_image(task["type"], task["source"])
        people = detect_people(image)
        output = f"output/{task_id}.jpg"
        draw_people(image, people, output)
        result = {"id": task_id, "status": "done",
                  "people": len(people), "output": output}
    except Exception as e:
        result = {"id": task_id, "status": "error", "error": str(e)}

    save_task(result)
    channel.basic_ack(delivery_tag=method.delivery_tag)
    print(f"[worker {os.getpid()}] {task['source']} -> {result['status']}, "
          f"osoby: {result.get('people')}")


def run_worker():
    connection, channel = connect()
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE, on_message_callback=on_message)
    print(f"[worker {os.getpid()}] worker started")
    channel.start_consuming()


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    processes = []
    for _ in range(count):
        p = Process(target=run_worker)
        p.start()
        processes.append(p)
    for p in processes:
        p.join()
