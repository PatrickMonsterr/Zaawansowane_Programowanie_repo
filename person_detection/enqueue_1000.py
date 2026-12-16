import os

import requests

# z localhost na windowsie szlo bardzo wolno
API = "http://127.0.0.1:5000"

files = sorted(os.listdir("images"))
files = [f for f in files if f.endswith(".jpg")]
session = requests.Session()

for i in range(1000):
    path = "images/" + files[i % len(files)]
    response = session.get(API + "/detect/local", params={"path": path})
    if (i + 1) % 100 == 0:
        print(f"zakolejkowano {i + 1}/1000")
