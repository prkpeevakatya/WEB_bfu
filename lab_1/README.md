# Лабораторная работа №1. Первый HTTP-сервер в Docker

JSON-ответ сервера.

## Запуск

Из папки `lab_1` выполните:

```powershell
docker compose up -d --build
```

Откройте [локальный сервер](http://localhost:18080/). Для остановки выполните `docker compose down`.

## Проверка

В этой папке выполните `docker compose up -d --build`, затем `curl.exe -i http://localhost:18080/`.
В первой строке ответа видны версия HTTP и статус 200. Заголовок Content-Type описывает формат JSON. После пустой строки идёт тело с названием сервиса.
Docker собирает образ по Dockerfile, Compose запускает контейнер и связывает порт 18080 компьютера с портом 8000 сервера. Остановка: `docker compose down`.
