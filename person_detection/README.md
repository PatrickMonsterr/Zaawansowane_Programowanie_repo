# Liczenie osob na zdjeciu (RabbitMQ)

Model: gotowy detektor HOG + SVM z OpenCV
(`cv2.HOGDescriptor_getDefaultPeopleDetector`).
Najlepiej wykrywa cale sylwetki stojacych osob (np. przechodniow).

## Uruchomienie

```
pip install -r requirements.txt
docker compose up -d          # RabbitMQ + dashboard
python app.py                 # API na http://localhost:5000
                              # dokumentacja: http://localhost:5000/docs
python worker.py 8            # 8 konsumerow rownolegle
```

Dashboard RabbitMQ: http://localhost:15672 (guest / guest),
zakladka **Queues** -> `person_detection` (wykresy publish / deliver / ack).

## Endpointy

| Metoda | Adres | Opis |
|---|---|---|
| GET | `/detect/local?path=images/1.jpg` | zdjecie z dysku |
| GET | `/detect/url?url=https://...` | zdjecie z Internetu |
| POST | `/detect/upload` (pole `file`) | przeslanie zdjecia |
| GET | `/tasks/<id>` | status i wynik zadania |

Kazdy z trzech pierwszych zwraca `{"task_id": "..."}`, a zadanie
trafia na kolejke. Status: `queued` -> `processing` -> `done` / `error`.
Wynik `done` zawiera liczbe osob (`people`) i sciezke do zdjecia
z narysowanymi prostokatami (folder `output/`).

Przyklady:

```
curl "http://localhost:5000/detect/local?path=images/1.jpg"
curl -F file=@images/1.jpg http://localhost:5000/detect/upload
curl http://localhost:5000/tasks/<id>
```

## Prezentacja: 1000 zdjec

1. `python prepare_images.py` - pobiera nagranie przechodniow z repo
   OpenCV (`vtest.avi`) i zapisuje 1000 zdjec do `images/`.
2. Uruchom API, kilka/kilkanascie workerow (`python worker.py 8`)
   i otworz dashboard.
3. `python enqueue_1000.py` - kolejkuje 1000 zdjec z `images/` i pokaz wykresy na dashboardzie.
