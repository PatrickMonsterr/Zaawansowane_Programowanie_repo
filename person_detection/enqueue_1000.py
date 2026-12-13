"""Kolejkuje 1000 zdjec z folderu images/ (pliki uzywane w kolko)."""
import os
import sys

import requests

# 127.0.0.1 zamiast localhost: na Windowsie localhost najpierw probuje IPv6
# i kazde zapytanie traci na tym czas
API = "http://127.0.0.1:5000"
FOLDER = sys.argv[1] if len(sys.argv) > 1 else "images"
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 1000

files = [os.path.join(FOLDER, f) for f in sorted(os.listdir(FOLDER))
         if f.lower().endswith((".jpg", ".jpeg", ".png"))]
if not files:
    sys.exit(f"Brak zdjec w folderze {FOLDER}")

session = requests.Session()
for i in range(COUNT):
    path = files[i % len(files)]
    r = session.get(API + "/detect/local", params={"path": path})
    if (i + 1) % 100 == 0:
        print(f"zakolejkowano {i + 1}/{COUNT}, ostatnie id: "
              f"{r.json()['task_id']}")
