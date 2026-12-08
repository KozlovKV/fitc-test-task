# Тестовое задание для "Первой IT-компании"
Выполнил [Козлов Кирилл](https://github.com/KozlovKV)

## Описание архитектуры и приянытх решений
### Пакетный менеджер
Выбрал `poetry` в виду его легковесноти и более гибкой настройки через toml-файл

## Разработка
Установить зависимости:
```bash
poetry install
```

Запуск Django-команд:
```bash
poetry run python manage.py <cmd>
```
- Для просмотра команд можно написать `poetry run python manage.py`

Миграции:
```bash
poetry run python manage.py makemigrations
poetry run python manage.py migrate
```

## Запуск

## Работа с AI
`AGENTS.md` описывает правила работы агентов с репозиторием