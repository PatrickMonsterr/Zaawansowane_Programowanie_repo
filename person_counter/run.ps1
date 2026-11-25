# Uruchom z folderu person_counter (lub dostosuj ścieżki)

# 1. RabbitMQ z Management Plugin (wymaga Dockera)
docker compose up -d

# 2. Zależności
pip install -r requirements.txt

# 3. API (terminal 1)
python app.py

# 4. Konsumenci (terminal 2, 3, ... — uruchom kilka równolegle)
python worker.py

# 5. Demo: 1000 zdjęć w kolejce (terminal 3)
python enqueue_demo.py

# Sprawdzenie statusu zadania:
# curl http://localhost:5000/tasks/<task_id>
# Zdjęcie z prostokątami:
# curl -O http://localhost:5000/output/<task_id>.jpg
# Panel RabbitMQ: http://localhost:15672 (guest / guest)
