import json
import os
import threading
import uuid

import pika
from flask import Flask, jsonify, request

from common import QUEUE, UPLOAD_DIR, get_channel, load_task, save_task

app = Flask(__name__)

# Jedno wspolne polaczenie z RabbitMQ dla calego API (zamiast nowego
# przy kazdym zapytaniu). Polaczenie pika nie jest bezpieczne dla watkow,
# wiec dostep chroni blokada.
_lock = threading.Lock()
_conn = None
_channel = None


def publish(body):
    global _conn, _channel
    with _lock:
        for attempt in range(2):
            try:
                if _channel is None or _channel.is_closed:
                    _conn, _channel = get_channel()
                _channel.basic_publish(
                    exchange="",
                    routing_key=QUEUE,
                    body=body,
                    properties=pika.BasicProperties(delivery_mode=2))
                return
            except pika.exceptions.AMQPError:
                # polaczenie zerwane (np. restart RabbitMQ) - polacz ponownie
                _conn = _channel = None
                if attempt:
                    raise


def enqueue(kind, source):
    task_id = str(uuid.uuid4())
    save_task(task_id, {"id": task_id, "status": "queued"})
    publish(json.dumps({"id": task_id, "type": kind, "source": source}))
    return jsonify({"task_id": task_id}), 202


@app.get("/detect/local")
def detect_local():
    """Zdjecie z dysku, np. /detect/local?path=images/1.jpg"""
    path = request.args.get("path")
    if not path or not os.path.isfile(path):
        return jsonify({"error": "file not found"}), 400
    return enqueue("path", os.path.abspath(path))


@app.get("/detect/url")
def detect_url():
    """Zdjecie z Internetu, np. /detect/url?url=https://..."""
    url = request.args.get("url")
    if not url:
        return jsonify({"error": "missing url"}), 400
    return enqueue("url", url)


@app.post("/detect/upload")
def detect_upload():
    """Przeslanie zdjecia w polu formularza 'file'."""
    file = request.files.get("file")
    if file is None:
        return jsonify({"error": "missing file"}), 400
    ext = os.path.splitext(file.filename)[1] or ".jpg"
    path = os.path.join(UPLOAD_DIR, str(uuid.uuid4()) + ext)
    file.save(path)
    return enqueue("path", path)


@app.get("/tasks/<task_id>")
def task_status(task_id):
    task = load_task(task_id)
    if task is None:
        return jsonify({"error": "task not found"}), 404
    return jsonify(task)


if __name__ == "__main__":
    app.run(port=5000, threaded=True)
