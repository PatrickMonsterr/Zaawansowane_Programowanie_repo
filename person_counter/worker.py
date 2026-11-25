import json
import os
import sys
import time
import traceback
from pathlib import Path

import requests

from config import (
    BASE_DIR,
    STATE_DIR,
    UPLOADS_DIR,
    OUTPUT_DIR,
    NUM_WORKERS,
)
from detector import detect_and_annotate
from task_queue import TaskQueue, atomic_write_json


def read_state(task_id):
    path = STATE_DIR / f"{task_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(task_id, **fields):
    path = STATE_DIR / f"{task_id}.json"
    state = read_state(task_id) or {"id": task_id}
    state.update(fields)
    atomic_write_json(path, state)


def download_image(url, task_id):
    dest = UPLOADS_DIR / f"{task_id}_url.jpg"
    with requests.get(url, stream=True, timeout=30) as response:
        response.raise_for_status()
        with open(dest, "wb") as handle:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    handle.write(chunk)
    return dest


def process(task):
    task_id = task["task_id"]
    kind = task["kind"]
    source = task["source"]

    image_path = None
    try:
        write_state(task_id, status="processing", started_at=time.time())

        if kind == "url":
            image_path = download_image(source, task_id)
        else:
            image_path = source

        annotated = OUTPUT_DIR / f"{task_id}.jpg"
        count, boxes = detect_and_annotate(image_path, annotated)

        write_state(
            task_id,
            status="done",
            count=count,
            image_path=str(annotated),
            finished_at=time.time(),
        )
    except Exception as exc:  # pragma: no cover - runtime errors
        traceback.print_exc()
        write_state(
            task_id,
            status="failed",
            error=str(exc),
            finished_at=time.time(),
        )
    finally:
        if image_path is not None and kind == "url":
            try:
                os.remove(image_path)
            except OSError:
                pass


def main():
    queue = TaskQueue()
    print(f"[worker] mode={queue.mode}", flush=True)
    try:
        queue.consume(process)
    except KeyboardInterrupt:
        pass
    finally:
        queue.close()


if __name__ == "__main__":
    main()
