# Тестовое задание для "Первой IT-компании"
Выполнил [Козлов Кирилл](https://github.com/KozlovKV)

## Описание архитектуры и принятых решений
### Пакетный менеджер
Выбрал Poetry ввиду его легковесности и гибкой настройки через TOML-файл. Версии зависимостей зафиксированы в `poetry.lock`.

### Чеки
ФН, ФД и ФП вместе уникальны для всех участников, в том числе после отказа. Статус хранится в PostgreSQL ENUM. Модератор может вручную выставить «Вы выиграли».

Регистрация пользователя — `/accounts/register/`, кабинет — `/receipts/`, форма чека — `/receipts/new/`.

Период покупки — от `PROMO_START` включительно до `PROMO_END` исключительно (МСК). Подать чек можно и после окончания акции. Форма предлагает часовой пояс браузера; для покупки в другом регионе выбери пояс вручную. Время в момент перевода часов должно быть однозначным.

В кабинете последние чеки идут первыми, по 10 на странице. По заголовку колонки можно отсортировать всю историю по дате покупки, статусу, сумме или дате регистрации. Повторный клик меняет направление. Сортировка и переходы по страницам работают без перезагрузки, порядок сохраняется в ссылке.

Модератор в админке выбирает статус вручную. Для отказа нужна причина. Пункты «На сайт», «Правила», «Профиль» и уведомления в шапке оставлены заглушками по макету.

Сценарии регистрации и чтения используют Pydantic DTO. HTML-кабинет и JSON API получают данные через один сервис, который ограничивает выборку владельцем.

### Стилизация
Tailwind CLI собирает `frontend/style.css` в `receipts/static/receipts/app.css`. Директивы `@source` подключают HTML-шаблоны и JS кабинета. В режиме `css:watch` изменение класса в шаблоне запускает пересборку.

Цвета кнопок, фокуса и статусов заданы в `@theme`. Например, кнопка использует `bg-accent` и `hover:bg-accent-hover`. Интерфейс и стандартные формы Django используют русский язык.

## API
`GET /api/receipts/?page=1` — чеки текущего пользователя, по 10 на странице. Вход по сессии Django. Контракт OpenAPI 3.1 — `/openapi.json`.

## Разработка
Для локального Django опубликуй порт БД: `docker compose -f compose.yaml -f compose.dev.yaml up -d postgres`. Порт доступен на `127.0.0.1`, его можно изменить в `DJANGO_POSTGRES_PORT`.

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

GitHub Actions проверяет Ruff на файлах Linux-клона, миграции и тесты на PostgreSQL. Отдельная проверка собирает production-образ и запрашивает страницу входа и собранный CSS.

## Запуск
1. Скопировать `.env.example` в `.env`
   1. Сгенерировать надёжные ключи для `DJANGO_SECRET_KEY` (от 32 символов) и `POSTGRES_PASSWORD` можно через `python -c "import secrets; print(secrets.token_hex(32))"` либо `openssl rand --base64 32`
2. Указать период акции по Москве в формате `YYYY-MM-DDTHH:MM`
3. Для своего домена указать `DJANGO_ALLOWED_HOSTS`. При локальном запуске переменная опциональна
4. Выполнить `docker compose up --build -d`. Compose создаст том PostgreSQL, дождётся миграций, соберёт статику и запустит Gunicorn с `DEBUG=False`.

При переходе со старого `POSTGRES_VOLUME_PATH` новый том будет пустым. Для переноса останови запись и до обновления выполни:
```bash
docker compose exec postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/receipts.dump'
docker compose cp postgres:/tmp/receipts.dump ../receipts.dump
```
После обновления запусти только `postgres`, восстанови данные и продолжи обычный запуск:
```bash
docker compose up -d --wait postgres
docker compose cp ../receipts.dump postgres:/tmp/receipts.dump
docker compose exec postgres sh -c 'pg_restore --exit-on-error --single-transaction --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB" /tmp/receipts.dump'
```

Сайт доступен по адресу [`http://localhost:8000/`](http://localhost:8000/)

Gunicorn использует один воркер `gthread` с двумя потоками. Пока одно соединение ждёт HTTP-запрос, сервер может обслужить другое. В прежнем режиме `sync` воркер достиг таймаута во время чтения сокета, ещё до передачи запроса Django. Сообщение Gunicorn `Perhaps out of memory?` в этом случае сопровождает завершение воркера сигналом `SIGKILL`.

### Админка
Админка доступна по адресу [`http://localhost:8000/admin/`](http://localhost:8000/admin/)

Для создания админа надо выполнить `docker compose exec web python manage.py createsuperuser` 

Для модератора зарегистрируй обычный аккаунт и выполни:
```bash
docker compose exec web python manage.py grant_receipt_moderator <username>
```
Команда включает `is_staff` и добавляет активный аккаунт в группу «Модераторы чеков» с правами просмотра и изменения чеков. В шапке появится ссылка «Модерация».

## Объём
Готовы регистрация чека, кабинет, модерация и API. Дополнительно реализованы выбор часового пояса, статус победителя, OpenAPI, тесты и CI. QR-ввод, фото, автообновление статусов и CSV оставлены за рамками этой версии.

## Работа с AI
`AGENTS.md` описывает правила работы агентов с репозиторием

1. ИИ помог с конфигурацией Ruff, настройками Pydantic, интеграцией Django с PostgreSQL и проверкой пользовательского сценария в браузере.
2. Первый тестовый образ сохранял исполняемый бит у Python-файлов из Windows. Ruff обнаружил это внутри Linux-контейнера, права исправлены при сборке.
3. При дальнейшей доработке стоит автоматизировать браузерную проверку формы и мобильного кабинета в CI.
