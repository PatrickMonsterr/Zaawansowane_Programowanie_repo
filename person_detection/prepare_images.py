"""Pobiera nagranie przechodniow z repo OpenCV i zapisuje 1000 zdjec
do folderu images/ (795 klatek + brakujace jako lustrzane odbicia)."""
import os
import urllib.request

import cv2

URL = ("https://raw.githubusercontent.com/opencv/opencv/4.x/"
       "samples/data/vtest.avi")
VIDEO = "vtest.avi"
FOLDER = "images"
COUNT = 1000

if not os.path.exists(VIDEO):
    print("Pobieranie", URL)
    urllib.request.urlretrieve(URL, VIDEO)

frames = []
cap = cv2.VideoCapture(VIDEO)
ok, frame = cap.read()
while ok:
    frames.append(frame)
    ok, frame = cap.read()
cap.release()

os.makedirs(FOLDER, exist_ok=True)
for i in range(COUNT):
    frame = frames[i % len(frames)]
    if i >= len(frames):
        frame = cv2.flip(frame, 1)
    cv2.imwrite(os.path.join(FOLDER, f"{i:04d}.jpg"), frame)
print(f"Zapisano {COUNT} zdjec w folderze {FOLDER}/")
