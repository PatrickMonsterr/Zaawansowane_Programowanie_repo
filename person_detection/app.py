import json
import os
import uuid

import pika
import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile

from common import QUEUE, connect, load_task, save_task

app = FastAPI()


def add_to_queue(source_type, source):
    task_id = str(uuid.uuid4())
    save_task({"id": task_id, "status": "queued"})

    message = {"id": task_id, "type": source_type, "source": source}
    connection, channel = connect()
    channel.basic_publish(
        exchange="",
        routing_key=QUEUE,
        body=json.dumps(message),
        properties=pika.BasicProperties(delivery_mode=2))
    connection.close()

    return {"task_id": task_id}


@app.get("/detect/local", status_code=202)
def detect_local(path: str):
    if not os.path.isfile(path):
        raise HTTPException(400, "file not found")
    return add_to_queue("file", path)


@app.get("/detect/url", status_code=202)
def detect_url(url: str):
    return add_to_queue("url", url)


@app.post("/detect/upload", status_code=202)
def detect_upload(file: UploadFile):
    path = f"uploads/{uuid.uuid4()}.jpg"
    with open(path, "wb") as f:
        f.write(file.file.read())
    return add_to_queue("file", path)


@app.get("/tasks/{task_id}")
def get_task(task_id: str):
    task = load_task(task_id)
    if task is None:
        raise HTTPException(404, "task not found")
    return task


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)
