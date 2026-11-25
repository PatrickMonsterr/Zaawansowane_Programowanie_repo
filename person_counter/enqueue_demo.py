import json
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import BASE_DIR, STATE_DIR, SAMPLES_DIR, UPLOADS_DIR, NUM_WORKERS  # noqa: E402
from task_queue import TaskQueue  # noqa: E402

TOTAL_TASKS = 1000

# picsum.photos pulls random photos from Unsplash; each seed gives a
# different image.


def download_image(seed, index):
    dest = SAMPLES_DIR / f"demo_{index:05d}.jpg"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    url = f"https://picsum.photos/seed/{seed}/640/480"
    with requests.get(url, stream=True, timeout=30) as response:
        response.raise_for_status()
        with open(dest, "wb") as handle:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    handle.write(chunk)
    return dest


def main():
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    # Download 1000 unique images.
    tasks = []
    for i in range(TOTAL_TASKS):
        seed = f"person-demo-{i + 1}"
        index = i + 1
        try:
            path = download_image(seed, index)
            size = path.stat().st_size
            print(f"[demo] {index}/{TOTAL_TASKS}: {path.name} ({size} bytes)")
        except Exception as exc:
            print(f"[demo] {index}/{TOTAL_TASKS}: download failed: {exc}")
            continue

        task_id = f"demo-{index:05d}"
        state = {
            "id": task_id,
            "status": "queued",
            "kind": "path",
            "source": str(path.resolve()),
            "created_at": time.time(),
            "started_at": None,
            "finished_at": None,
            "count": None,
            "image_path": None,
            "image_url": None,
            "error": None,
        }
        tmp = STATE_DIR / f"{task_id}.json.tmp"
        tmp.write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, STATE_DIR / f"{task_id}.json")
        source = str(path.resolve())
        task = {"task_id": task_id, "kind": "path", "source": source}
        tasks.append(task)

    queue = TaskQueue()
    print(f"[demo] queue mode={queue.mode}")
    batch = 100
    for start in range(0, len(tasks), batch):
        for task in tasks[start:start + batch]:
            queue.publish(task)
        print(f"[demo] enqueued {min(start + batch, len(tasks))}/{len(tasks)}")
    print(
        f"[demo] enqueued {len(tasks)} tasks. Start {NUM_WORKERS} workers, "
        "dashboard: http://localhost:15672"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
