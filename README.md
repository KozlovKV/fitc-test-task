# Тестовое задание для "Первой IT-компании"
Выполнил [Козлов Кирилл](https://github.com/KozlovKV)

## Описание архитектуры и приянытх решений
### Пакетный менеджер
Выбрал `poetry` в виду его легковесноти и более гибкой настройки через toml-файл

### Чеки
ФН, ФД и ФП вместе уникальны для всех участников, в том числе после отказа. Статус хранится в PostgreSQL ENUM. Модератор может вручную выставить «Вы выиграли».

Регистрация пользователя — `/accounts/register/`, кабинет — `/receipts/`, форма чека — `/receipts/new/`.

## Разработка
Стили: `npm ci`, затем `npm run css:watch`. Разовая сборка: `npm run css:build`.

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

Линтер
```bash
poetry run ruff check .
# Если нашлись ошибки, можно попытаться исправить автоматически
poetry run ruff check --fix .
```

Форматирование:
```bash
poetry run ruff format --check .
# Если нашлись ошибки
poetry run ruff format .
```

Миграции в Docker: `docker compose run --rm migrate`.

## Запуск

## Работа с AI
`AGENTS.md` описывает правила работы агентов с репозиторием

1. Использовался для быстрого подборка конфига линтера и подгонки известных мне методов работы с Pydantic под Django