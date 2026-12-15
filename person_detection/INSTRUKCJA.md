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

Mozna w terminalu (`curl.exe`) albo w przegladarce na http://localhost:5000/docs: klikamy endpoint -> Try it out -> wpisujemy parametr -> Execute.

Kazdy z trzech pierwszych endpointow zwraca tylko numer zadania. Wynik odczytuje sie potem przez `GET /tasks/{task_id}`.

### 1. GET /detect/local - zdjecie z dysku

```
curl.exe "http://localhost:5000/detect/local?path=images/0000.jpg"
```

Odpowiedz (kod 202):

```
{"task_id": "7a3f9c21-5b2e-4d1a-9f3c-1e2d3c4b5a6f"}
```

Test bledu - plik ktorego nie ma:

```
curl.exe "http://localhost:5000/detect/local?path=images/nie_ma.jpg"
```

Odpowiedz (kod 400):

```
{"detail": "file not found"}
```

### 2. GET /detect/url - zdjecie z internetu

```
curl.exe "http://localhost:5000/detect/url?url=https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg"
```

Odpowiedz (kod 202):

```
{"task_id": "..."}
```

Test bledu - zly adres:

```
curl.exe "http://localhost:5000/detect/url?url=https://nie-ma-takiej-strony.pl/a.jpg"
```

API i tak zwraca `task_id`, bo zdjecie pobiera dopiero worker. Blad widac dopiero w `/tasks/{task_id}`:

```
{"id": "...", "status": "error", "error": "..."}
```

### 3. POST /detect/upload - wyslanie zdjecia

```
curl.exe -F "file=@images/0300.jpg" http://localhost:5000/detect/upload
```

`-F` wysyla formularz, `file` to nazwa pola, `@` znaczy ze curl ma wyslac zawartosc pliku. W /docs przy tym endpoincie jest przycisk do wybrania pliku.

Odpowiedz (kod 202):

```
{"task_id": "..."}
```

Przeslany plik zapisuje sie w folderze `uploads`.

### 4. GET /tasks/{task_id} - status i wynik

Wklejamy numer z odpowiedzi jednego z endpointow wyzej:

```
curl.exe http://localhost:5000/tasks/7a3f9c21-5b2e-4d1a-9f3c-1e2d3c4b5a6f
```

Mozliwe odpowiedzi (kod 200):

```
{"id": "...", "status": "queued"}
{"id": "...", "status": "processing"}
{"id": "...", "status": "done", "people": 3, "output": "output/<task_id>.jpg"}
{"id": "...", "status": "error", "error": "..."}
```

`queued` - czeka w kolejce, `processing` - worker liczy, `done` - gotowe, `error` - cos poszlo nie tak. Jak jest `queued` albo `processing` to pytamy jeszcze raz za chwile.

Test bledu - zly numer:

```
curl.exe http://localhost:5000/tasks/zly-numer
```

Odpowiedz (kod 404):

```
{"detail": "task not found"}
```

Wyniki sa tez na dysku: `tasks/<task_id>.json` (status i liczba osob) i `output/<task_id>.jpg` (zdjecie z zaznaczonymi osobami).

### Test kolejki (bez workera)

1. Wylaczamy workery (Ctrl+C), API zostaje wlaczone.
2. Wysylamy zdjecie przez `/detect/local` i sprawdzamy `/tasks/{task_id}` - status `queued`, a w dashboardzie RabbitMQ jest 1 wiadomosc w kolejce.
3. Wlaczamy `python worker.py 1` - worker od razu bierze zadanie.
4. Jeszcze raz `/tasks/{task_id}` - status `done`, kolejka pusta.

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
