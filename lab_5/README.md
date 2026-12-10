# Лабораторная работа №5. Автоматическое тестирование

Тесты бизнес-правил и HTTP-маршрутов.

## Запуск

Из папки `lab_5` выполните:

```powershell
docker compose up -d --build
```

Откройте [локальный сервер](http://localhost:18080/). Для остановки выполните `docker compose down`.

## Проверка

`docker compose exec api sh -c "DATABASE=/tmp/test-bootstrap.sqlite python -m coverage run --source=. -m unittest -v && python -m coverage report -m"`. Мок проверяет, попадают ли ошибочные данные в репозиторий. Интеграционный тест выполняет весь CRUD через HTTP-клиент Flask и отдельную временную БД.
