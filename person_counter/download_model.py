import os
import sys
import tarfile
import tempfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import MODELS_DIR, DNN_MODEL_PB, DNN_MODEL_PBTXT  # noqa: E402

TF_MODEL_URL = (
    "http://download.tensorflow.org/models/object_detection/"
    "ssd_mobilenet_v1_coco_2017_11_17.tar.gz"
)
PBTXT_URL = (
    "https://raw.githubusercontent.com/opencv/opencv_extra/"
    "master/testdata/dnn/ssd_mobilenet_v1_coco_2017_11_17.pbtxt"
)


def download_file(url, dest):
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[download] already exists: {dest}")
        return dest
    print(f"[download] {url} -> {dest}")
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        with open(dest, "wb") as handle:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    handle.write(chunk)
    print(f"[download] done: {dest} ({dest.stat().st_size} bytes)")
    return dest


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[download] {TF_MODEL_URL}")
    tmp_tar = Path(tempfile.gettempdir()) / "ssd_mobilenet_v1_coco.tar.gz"
    download_file(TF_MODEL_URL, tmp_tar)

    with tarfile.open(tmp_tar, "r:gz") as tar:
        tar.extractall(str(MODELS_DIR))
        for member in tar.getmembers():
            name = Path(member.name).name
            print(f"[download] extracted: {MODELS_DIR / name}")

    try:
        tmp_tar.unlink()
    except OSError:
        pass

    # The TF archive does not include a .pbtxt, so download the matching one
    # from OpenCV Extra (same ssd_mobilenet_v1_coco_2017_11_17 graph).
    download_file(PBTXT_URL, DNN_MODEL_PBTXT)

    if not DNN_MODEL_PB.exists():
        print("[download] ERROR: frozen_inference_graph.pb missing")
        return 1
    if not DNN_MODEL_PBTXT.exists():
        print("[download] ERROR: ssd_mobilenet_v1_coco.pbtxt missing")
        return 1

    print("[download] model files ready in", MODELS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
