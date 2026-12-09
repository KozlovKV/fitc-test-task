# Тестовое задание для "Первой IT-компании"
Выполнил [Козлов Кирилл](https://github.com/KozlovKV)

## Описание архитектуры и принятых решений
### Пакетный менеджер
Выбрал Poetry ввиду его легковесности и гибкой настройки через TOML-файл. Версии зависимостей зафиксированы в `poetry.lock`.

### Чеки
ФН, ФД и ФП вместе уникальны для всех участников, в том числе после отказа. Статус хранится в PostgreSQL ENUM. Модератор может вручную выставить «Вы выиграли».

Регистрация пользователя — `/accounts/register/`, кабинет — `/receipts/`, форма чека — `/receipts/new/`.

Период покупки — от `PROMO_START` включительно до `PROMO_END` исключительно (МСК). Подать чек можно и после окончания акции. Форма предлагает часовой пояс браузера; для покупки в другом регионе выбери пояс вручную. Время в момент перевода часов должно быть однозначным.

В кабинете последние чеки идут первыми, по 10 на странице. Модератор в админке выбирает статус вручную. Для отказа нужна причина.

Сценарии регистрации и чтения используют Pydantic DTO. HTML-кабинет и JSON API получают данные через один сервис, который ограничивает выборку владельцем.

## API
`GET /api/receipts/?page=1` — чеки текущего пользователя, по 10 на странице. Вход по сессии Django. Контракт OpenAPI 3.1 — `/openapi.json`.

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

Проверки в Docker:
```bash
docker compose run --build --rm tests
docker compose run --rm tests ruff check .
docker compose run --rm tests ruff format --check .
```

GitHub Actions запускает Ruff и Django-тесты на PostgreSQL при push и pull request, проверяет наличие миграций для изменений моделей.

## Запуск

1. Скопируй `.env.example` в `.env`. Заполни `DJANGO_SECRET_KEY` (от 32 символов) и `POSTGRES_PASSWORD`. Для генерации каждого значения можно использовать `python -c "import secrets; print(secrets.token_hex(32))"`.
2. Создай каталог для данных PostgreSQL. Укажи его абсолютный путь в `POSTGRES_VOLUME_PATH`. Для Docker Desktop на Windows путь к `C:\data\receipts` в Linux VM обычно выглядит как `/run/desktop/mnt/host/c/data/receipts`.
3. Укажи период акции по Москве в формате `YYYY-MM-DDTHH:MM`. Для своего домена добавь его в `DJANGO_ALLOWED_HOSTS`.
4. Выполни `docker compose up --build -d` и открой [кабинет](http://localhost:8000/). Compose дождётся миграций, соберёт статику и запустит Gunicorn с `DEBUG=False`.

Для первого входа в [админку](http://localhost:8000/admin/) выполни `docker compose exec web python manage.py createsuperuser`. Для модератора создай обычного активного пользователя, включи «Статус персонала» и выдай права просмотра и изменения чеков.

## Объём
Готовы регистрация чека, кабинет, модерация и API. Дополнительно реализованы выбор часового пояса, статус победителя, OpenAPI, тесты и CI. QR-ввод, фото, автообновление статусов и CSV оставлены за рамками этой версии.

## Работа с AI
`AGENTS.md` описывает правила работы агентов с репозиторием

1. ИИ помог с конфигурацией Ruff, настройками Pydantic, интеграцией Django с PostgreSQL и проверкой пользовательского сценария в браузере.
2. Первый тестовый образ сохранял исполняемый бит у Python-файлов из Windows. Ruff обнаружил это внутри Linux-контейнера, права исправлены при сборке.
3. При дальнейшей доработке стоит автоматизировать браузерную проверку формы и мобильного кабинета в CI.