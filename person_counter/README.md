# Liczenie osób na zdjęciu — API (ocena 5)

Projekt spełnia wymagania na ocenę **5**:

- `GET /count?path=<ścieżka>` — analizuje zdjęcie z dysku
- `GET /count?url=<adres>` — analizuje zdjęcie z Internetu
- `POST /count` — przyjmuje plik zdjęcia (pole `file`, multipart)
- Każde z powyższych zakolejkuje zadanie i zwraca **ID zadania** (`202 Accepted`)
- `GET /tasks/<task_id>` — weryfikacja statusu (`queued/processing/done/failed`) i wyniku: liczba wykrytych osób
- `GET /output/<plik>` — pobranie zdjęcia z naniesionymi prostokątami wokół wykrytych osób

## Architektura

- **API** — Flask (`app.py`)
- **Kolejka** — RabbitMQ przez `pika` (`task_queue.py`) z wbudowaną lokalną kolejką plikową jako fallback, gdy RabbitMQ jest niedostępny (aplikacja sama wykryje tryb i escritas logi)
- **Konsumenci** — `worker.py`, uruchamialna dowolna liczba równoległych instancji
- **Detekcja** — OpenCV DNN z modelem **SSD MobileNet v1** z TensorFlow Object Detection API (klasa `person`, COCO id=1), non-maximum suppression, rysowanie zielonych prostokątów, zapis do `output/`. Model jest pobierany automatycznie przez `download_model.py` (z TF model zoo + OpenCV Extra pbtxt).
- **Stany zadań** — pliki JSON w `state/` (zapis atomowy, bezpieczny przy wielu konsumentach)

## Endpoints

| Endpoint | Metoda | Opis |
|---|---|---|
| `GET /` | — | Lista endpointów i tryb kolejki |
| `GET /health` | — | Status serwisu |
| `GET /count?path=…` | GET | Zdjęcie z dysku → zwraca `task_id` |
| `GET /count?url=…` | GET | Zdjęcie z URL → zwraca `task_id` |
| `POST /count` | POST | Plik w formularzu (`file`) → zwraca `task_id` |
| `GET /tasks/<task_id>` | GET | Status + `count`, `image_path`, `image_url`, ewentualny `error` |
| `GET /output/<plik>` | GET | Zdjęcie z prostokątami wokół osób |

Przykład odpowiedzi:
```json
POST /count   →  { "task_id": "a980111b-...", "status": "queued" }
GET  /tasks/<id> → { "task_id": "...", "status": "done", "count": 3,
                     "image_path": ".../output/<id>.jpg",
                     "image_url": "/output/<id>.jpg" }
```

## Uruchomienie (pełny scenariusz, ocena 5)

### 1. RabbitMQ z panelem Management Plugin (wymagane dla dashboardu)

```powershell
cd person_counter
docker compose up -d
```

- AMQP: `localhost:5672`
- Panel zarządzania: http://localhost:15672 (użytkownik `guest`, hasło `guest`)
- W panelu zakładka **Queues** → `person_counting` oraz **Connections/Channels** pokazuje publikowanie i konsumowanie wiadomości (wykrywki w zakładce Overview).

### 2. Zainstaluj zależności i pobierz model detekcji

```powershell
pip install -r requirements.txt
python download_model.py
```

### 3. Uruchom API

```powershell
python app.py
```
Dostępne pod `http://localhost:5000`.

### 4. Uruchom konsumentów (równolegle, np. 3 w osobnych terminalach)

```powershell
python worker.py
```

### 5. Demo: 1000 zdjęć w kolejce

```powershell
python enqueue_demo.py
```

Skrypt pobiera kilka przykładowych zdjęć, przygotowuje 1000 zadań i wkolejkowuje je. W panelu RabbitMQ (http://localhost:15672) zobaczysz kolejkę `person_counting` oraz wykrywki publish/consume podczas pracy konsumentów. Status poszczególnych zadań sprawdzasz przez `GET /tasks/<task_id>`.

Przykład klienta (PowerShell):
```powershell
Invoke-RestMethod "http://localhost:5000/count?url=https://example.com/zdjecie.jpg"
# → zwraca task_id, potem:
Invoke-RestMethod "http://localhost:5000/tasks/<task_id>"
```

## Pliki

- `app.py` — API Flask (4 endpointy)
- `worker.py` — konsument kolejki + detekcja
- `detector.py` — OpenCV DNN + SSD MobileNet v1 (TensorFlow Object Detection API), NMS, rysowanie prostokątów
- `task_queue.py` — RabbitMQ (pika) lub lokalna kolejka plikowa (fallback)
- `config.py` — konfiguracja i katalogi (`state`, `uploads`, `output`, `samples`, `queue_local`, `models`)
- `enqueue_demo.py` — wkolejkowanie 1000 zdjęć do testów/wydobywania
- `download_model.py` — pobranie modelu SSD MobileNet z TF model zoo + pbtxt z OpenCV Extra
- `docker-compose.yml` — RabbitMQ z Management Plugin
- `run.ps1` — skrypt pomocniczy uruchamiający cały stos

## Wymagania

Python 3.10+, Docker (opcjonalnie, dla RabbitMQ z panelem), `pip install -r requirements.txt` (`opencv-contrib-python-headless==4.8.1.78`, `flask`, `requests`, `pika`).
