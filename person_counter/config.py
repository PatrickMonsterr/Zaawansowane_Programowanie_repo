import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

STATE_DIR = BASE_DIR / "state"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
SAMPLES_DIR = BASE_DIR / "samples"
QUEUE_DIR = BASE_DIR / "queue_local"
MODELS_DIR = BASE_DIR / "models"

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.environ.get("RABBITMQ_PORT", "5672"))
RABBITMQ_QUEUE = os.environ.get("RABBITMQ_QUEUE", "person_counting")

# Try RabbitMQ first; fall back to the built-in local queue when unavailable.
USE_RABBITMQ = (
    os.environ.get("USE_RABBITMQ", "auto").lower() not in ("0", "false", "no")
)

NUM_WORKERS = int(os.environ.get("NUM_WORKERS", "3"))

# SSD MobileNet (TensorFlow Object Detection API) settings.
DNN_CONF_THRESHOLD = float(os.environ.get("DNN_CONF_THRESHOLD", "0.5"))
DNN_NMS_THRESHOLD = float(os.environ.get("DNN_NMS_THRESHOLD", "0.4"))
DNN_INPUT_SIZE = int(os.environ.get("DNN_INPUT_SIZE", "300"))
PERSON_CLASS_ID = 1  # COCO class id for "person"

DNN_MODEL_PB = MODELS_DIR / "frozen_inference_graph.pb"
DNN_MODEL_PBTXT = MODELS_DIR / "ssd_mobilenet_v1_coco.pbtxt"

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

for directory in (
    STATE_DIR,
    UPLOADS_DIR,
    OUTPUT_DIR,
    SAMPLES_DIR,
    QUEUE_DIR,
    MODELS_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)

API_HOST = os.environ.get("API_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("API_PORT", "5000"))
