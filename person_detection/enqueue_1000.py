"""Kolejkuje 1000 zdjec z folderu images/ (pliki uzywane w kolko)."""
import os
import sys

import requests

API = "http://localhost:5000"
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "images"
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 1000

files = [os.path.join(FOLDER, f) for f in sorted(os.listdir(FOLDER))
         if f.lower().endswith((".jpg", ".jpeg", ".png"))]
if not files:
    sys.exit(f"Brak zdjec w folderze {FOLDER}")

for i in range(COUNT):
    path = files[i % len(files)]
    r = requests.get(API + "/detect/local", params={"path": path})
    if (i + 1) % 100 == 0:
        print(f"zakolejkowano {i + 1}/{COUNT}, ostatnie id: "
              f"{r.json()['task_id']}")
