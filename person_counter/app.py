import json
import os
import time
import uuid
from pathlib import Path

from flask import Flask, request, jsonify, send_file

from config import (
    BASE_DIR,
    STATE_DIR,
    UPLOADS_DIR,
    OUTPUT_DIR,
    ALLOWED_EXTENSIONS,
    API_HOST,
    API_PORT,
)
from task_queue import TaskQueue, atomic_write_json

app = Flask(__name__)

queue = TaskQueue()
print(f"[api] queue mode={queue.mode}", flush=True)


def _new_state(task_id, kind, source):
    return {
        "id": task_id,
        "status": "queued",
        "kind": kind,
        "source": source,
        "created_at": time.time(),
        "started_at": None,
        "finished_at": None,
        "count": None,
        "image_path": None,
        "image_url": None,
        "error": None,
    }


def _enqueue(kind, source):
    task_id = str(uuid.uuid4())
    state = _new_state(task_id, kind, source)
    atomic_write_json(STATE_DIR / f"{task_id}.json", state)
    queue.publish({"task_id": task_id, "kind": kind, "source": source})
    return task_id


def _read_state(task_id):
    path = STATE_DIR / f"{task_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@app.get("/")
def index():
    return jsonify(
        {
            "service": "person-counter-api",
            "endpoints": {
                "GET /count?path=<file>": "analyse image from disk",
                "GET /count?url=<url>": "analyse image from the Internet",
                "POST /count": "upload image (multipart field 'file')",
                "GET /tasks/<task_id>": "task status and result",
                "GET /output/<filename>": "download annotated image",
            },
            "queue": queue.mode,
        }
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok", "queue": queue.mode})


@app.get("/count")
def count_from_path_or_url():
    path = request.args.get("path")
    url = request.args.get("url")
    if path:
        if not os.path.isfile(path):
            return jsonify({"error": f"file not found: {path}"}), 400
        task_id = _enqueue("path", str(Path(path).resolve()))
    elif url:
        task_id = _enqueue("url", url)
    else:
        return jsonify({"error": "provide 'path' or 'url'"}), 400
    return jsonify({"task_id": task_id, "status": "queued"}), 202


@app.post("/count")
def count_from_upload():
    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "missing 'file' field"}), 400
    if not _allowed_file(file.filename):
        return jsonify({"error": "unsupported file type"}), 400
    name = f"{uuid.uuid4().hex}{Path(file.filename).suffix.lower()}"
    dest = UPLOADS_DIR / name
    file.save(dest)
    task_id = _enqueue("path", str(dest.resolve()))
    return jsonify({"task_id": task_id, "status": "queued"}), 202


@app.get("/tasks/<task_id>")
def task_status(task_id):
    state = _read_state(task_id)
    if state is None:
        return jsonify({"error": "task not found"}), 404
    response = {
        "task_id": state["id"],
        "status": state["status"],
        "kind": state["kind"],
        "count": state["count"],
    }
    if state["error"]:
        response["error"] = state["error"]
    if state["image_path"]:
        response["image_path"] = state["image_path"]
        response["image_url"] = f"/output/{Path(state['image_path']).name}"
    if state["created_at"]:
        response["created_at"] = state["created_at"]
    if state["finished_at"]:
        response["finished_at"] = state["finished_at"]
    return jsonify(response)


@app.get("/output/<filename>")
def output_file(filename):
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        return jsonify({"error": "file not found"}), 404
    return send_file(file_path, mimetype="image/jpeg")


if __name__ == "__main__":
    app.run(host=API_HOST, port=API_PORT, threaded=True)
