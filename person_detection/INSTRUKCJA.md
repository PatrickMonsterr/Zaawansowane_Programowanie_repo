# Instrukcja

Wszystko odpalamy w folderze `person_detection`. W PowerShellu trzeba pisac `curl.exe` zamiast `curl`.

## Instalacja

```
python -m pip install -r requirements.txt
python prepare_images.py
```

`prepare_images.py` pobiera filmik z przechodniami z repo OpenCV i robi z niego 1000 zdjec w folderze `images`.

## Uruchomienie

Kazde w osobnym terminalu:

```
docker compose up -d
python app.py
python worker.py 4
```

- RabbitMQ dashboard: http://localhost:15672 (guest / guest)
- API: http://localhost:5000, dokumentacja: http://localhost:5000/docs
- liczba przy `worker.py` to ile workerow ma dzialac naraz

## Endpointy

- `GET /detect/local?path=...` - zdjecie z dysku
- `GET /detect/url?url=...` - zdjecie z internetu
- `POST /detect/upload` - wyslanie zdjecia (pole `file`)
- `GET /tasks/{id}` - status i wynik

Pierwsze trzy zwracaja `task_id`, zadanie idzie na kolejke i liczy je worker.

## Testowanie

```
curl.exe "http://localhost:5000/detect/local?path=images/0000.jpg"
curl.exe "http://localhost:5000/detect/url?url=https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg"
curl.exe -F "file=@images/0300.jpg" http://localhost:5000/detect/upload
```

Potem z `task_id` z odpowiedzi:

```
curl.exe http://localhost:5000/tasks/<task_id>
```

Jak jest `"status": "done"` to w `people` jest liczba osob, a w folderze `output` zdjecie z zaznaczonymi osobami.

## 1000 zdjec

```
python worker.py 8
python enqueue_1000.py
```

W dashboardzie w Queues -> `person_detection` widac na wykresach jak wiadomosci wpadaja na kolejke i jak workery je zdejmuja.

## Wylaczenie

Ctrl+C w terminalach z API i workerami, potem `docker compose down`.

## Problemy

- `module 'cv2' has no attribute 'HOGDescriptor'` - jest zainstalowany OpenCV 5, trzeba wersje 4: `python -m pip install "opencv-python<5"`
- `AMQPConnectionError` - nie dziala RabbitMQ, trzeba wlaczyc Docker Desktop i `docker compose up -d`
- zadanie caly czas `queued` - nie sa wlaczone workery
