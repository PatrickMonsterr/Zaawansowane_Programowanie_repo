import json
import os
import threading
import uuid

import pika
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile

from common import QUEUE, UPLOAD_DIR, get_channel, load_task, save_task

app = FastAPI(title="Liczenie osob na zdjeciu")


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
    return {"task_id": task_id}


@app.get("/detect/local", status_code=202)
def detect_local(path: str):
    """Zdjecie z dysku, np. /detect/local?path=images/0000.jpg"""
    if not os.path.isfile(path):
        raise HTTPException(400, "file not found")
    return enqueue("path", os.path.abspath(path))


@app.get("/detect/url", status_code=202)
def detect_url(url: str):
    """Zdjecie z Internetu, np. /detect/url?url=https://..."""
    return enqueue("url", url)


@app.post("/detect/upload", status_code=202)
def detect_upload(file: UploadFile = File(...)):
    """Przeslanie zdjecia w polu formularza 'file'."""
    ext = os.path.splitext(file.filename or "")[1] or ".jpg"
    path = os.path.join(UPLOAD_DIR, str(uuid.uuid4()) + ext)
    with open(path, "wb") as f:
        f.write(file.file.read())
    return enqueue("path", path)


@app.get("/tasks/{task_id}")
def task_status(task_id: str):
    task = load_task(task_id)
    if task is None:
        raise HTTPException(404, "task not found")
    return task


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)
