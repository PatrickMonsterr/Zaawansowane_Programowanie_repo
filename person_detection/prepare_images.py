import os
import urllib.request

import cv2

URL = ("https://raw.githubusercontent.com/opencv/opencv/4.x/"
       "samples/data/vtest.avi")

if not os.path.exists("vtest.avi"):
    print("Pobieranie nagrania...")
    urllib.request.urlretrieve(URL, "vtest.avi")

frames = []
video = cv2.VideoCapture("vtest.avi")
while True:
    ok, frame = video.read()
    if not ok:
        break
    frames.append(frame)

# film ma 795 klatek, reszte dobieram jako odbicia lustrzane
for i in range(1000 - len(frames)):
    frames.append(cv2.flip(frames[i], 1))

os.makedirs("images", exist_ok=True)
for i, frame in enumerate(frames[:1000]):
    cv2.imwrite(f"images/{i:04d}.jpg", frame)
print("Zapisano 1000 zdjec w folderze images")
