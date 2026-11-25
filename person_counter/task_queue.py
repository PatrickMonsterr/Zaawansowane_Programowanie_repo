import json
import os
import time
from pathlib import Path

try:
    import pika
except Exception:  # pika not installed
    pika = None

from config import (
    BASE_DIR,
    STATE_DIR,
    QUEUE_DIR,
    RABBITMQ_HOST,
    RABBITMQ_PORT,
    RABBITMQ_QUEUE,
    USE_RABBITMQ,
)

USE_RABBITMQ = USE_RABBITMQ and pika is not None


def atomic_write_json(path, obj, retries=30, delay=0.05):
    """Atomic JSON write with retries (Windows file-lock races)."""
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    last_error = None
    for _ in range(retries):
        try:
            tmp.write_text(json.dumps(obj), encoding="utf-8")
            os.replace(tmp, path)
            return
        except OSError as exc:  # pragma: no cover - platform dependent
            last_error = exc
            time.sleep(delay)
    raise last_error


class TaskQueue:
    """RabbitMQ-backed task queue with a local file-based fallback."""

    def __init__(self):
        self.mode = "local"
        self._conn = None
        self._channel = None
        QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        if USE_RABBITMQ and self._connect_rabbitmq():
            self.mode = "rabbitmq"
            print("[task_queue] connected to RabbitMQ", flush=True)
        else:
            print(
                "[task_queue] RabbitMQ unavailable, using local queue",
                flush=True,
            )

    # ------------------------------------------------------------------ #
    # RabbitMQ
    # ------------------------------------------------------------------ #
    def _connect_rabbitmq(self):
        if pika is None:
            return False
        try:
            parameters = pika.ConnectionParameters(
                host=RABBITMQ_HOST,
                port=RABBITMQ_PORT,
                connection_attempts=1,
                retry_delay=0,
            )
            self._conn = pika.BlockingConnection(parameters)
            self._channel = self._conn.channel()
            self._channel.queue_declare(queue=RABBITMQ_QUEUE, durable=True)
            self._channel.basic_qos(prefetch_count=1)
            return True
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"[task_queue] RabbitMQ connect failed: {exc}", flush=True)
            self._conn = None
            self._channel = None
            return False

    def publish(self, task):
        task_id = task["task_id"]
        if self.mode == "rabbitmq":
            body = json.dumps(task).encode("utf-8")
            properties = pika.BasicProperties(
                delivery_mode=2,
                message_id=task_id,
                content_type="application/json",
            )
            self._channel.basic_publish(
                exchange="",
                routing_key=RABBITMQ_QUEUE,
                body=body,
                properties=properties,
            )
        else:
            task_file = QUEUE_DIR / f"{task_id}.task"
            task_file.write_text(json.dumps(task))

    def consume(self, callback):
        if self.mode == "rabbitmq":
            self._consume_rabbitmq(callback)
        else:
            self._consume_local(callback)

    def _consume_rabbitmq(self, callback):
        def on_message(ch, method, properties, body):
            try:
                task = json.loads(body.decode("utf-8"))
            except Exception:
                ch.basic_ack(delivery_tag=method.delivery_tag)
                return
            try:
                callback(task)
            finally:
                ch.basic_ack(delivery_tag=method.delivery_tag)

        self._channel.basic_consume(
            queue=RABBITMQ_QUEUE,
            on_message_callback=on_message,
            auto_ack=False,
        )
        self._channel.start_consuming()

    def _consume_local(self, callback):
        claimed_dir = QUEUE_DIR / "claimed"
        claimed_dir.mkdir(parents=True, exist_ok=True)
        while True:
            task_files = sorted(QUEUE_DIR.glob("*.task"))
            if not task_files:
                time.sleep(0.5)
                continue
            for task_file in task_files:
                claimed = claimed_dir / task_file.name
                try:
                    os.replace(task_file, claimed)
                except OSError:
                    continue  # claimed by another worker
                try:
                    task = json.loads(claimed.read_text(encoding="utf-8"))
                except Exception:
                    claimed.unlink(missing_ok=True)
                    continue
                try:
                    callback(task)
                finally:
                    claimed.unlink(missing_ok=True)

    def close(self):
        if self._conn is not None and self._conn.is_open:
            self._conn.close()
