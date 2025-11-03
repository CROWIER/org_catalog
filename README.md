1)Склонировать проект

2)`cp .env.example .env`

3)Собрать образ `docker-compose build` и поднять его `docker-compose up`

4)Заполнить бд данными  `docker exec -it fastapi_app python seed_database.py`

5)Перейти на http://localhost:8000/docs