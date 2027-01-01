# NCF — каталог товаров с админ-панелью

Интернет-каталог (камеры, системы безопасности и т.п.) с заявками на покупку, отзывами, вопросами о товарах, новостями и собственной админ-панелью.

| Часть | Стек | Папка |
|---|---|---|
| Бэкенд (REST API) | Python 3.11+, Django 5.2, Django REST Framework, SimpleJWT | `back/` |
| Фронтенд (сайт + админка) | Vue 3, TypeScript, Vite, Pinia, Node 22 LTS | `Front/` |
| База данных | SQLite (один файл, отдельный сервер БД не нужен) | — |
| Развёртывание | Один Docker-контейнер (`Dockerfile`, `deploy/`) или вручную | корень |

Проект не привязан к хостингу: все домены, ключи и адреса задаются переменными окружения.

---

## Быстрый старт (локально)

### Бэкенд

```bash
cd back
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Linux/macOS:
export DEBUG=True
# Windows PowerShell:
# $env:DEBUG="True"

python manage.py migrate
python manage.py createsuperuser      # вход в админ-панель сайта
python manage.py runserver            # http://127.0.0.1:8000
```

`DEBUG=True` обязателен для локального запуска: без него Django считает окружение production-окружением и требует `SECRET_KEY` и `ALLOWED_HOSTS`. База — SQLite (`back/db.sqlite3`), а ключ генерируется случайно при каждом запуске.

### Фронтенд

```bash
cd Front
npm ci          # строго по package-lock.json
npm run dev     # http://localhost:5173
```

Dev-сервер Vite проксирует `/api` и `/media` на `http://127.0.0.1:8000`, поэтому бэкенд должен быть запущен.

- Сайт: http://localhost:5173
- Админ-панель: http://localhost:5173/admin/login. Вход только для пользователей с `is_staff` (суперпользователь подходит).

---

## Переменные окружения бэкенда

Полный шаблон с комментариями: [`back/.env.example`](back/.env.example). Django **не читает** `.env` сам. Переменные задаются в окружении процесса: systemd `Environment=`, `docker run -e`, панель хостинга и т.п.

| Переменная | Обязательна в production | Описание |
|---|---|---|
| `SECRET_KEY` | да (в Docker создаётся сам) | Минимум 50 символов. Генерация: `python -c "import secrets; print(secrets.token_urlsafe(50))"` (только буквы, цифры, `-` и `_`: в `.env` символы `$` и `#` портят значение). |
| `DEBUG` | — | `True` только локально. По умолчанию `False`. |
| `ALLOWED_HOSTS` | да | Домены API через запятую, например `api.shop.uz`. `*` запрещён. |
| `CORS_ALLOWED_ORIGINS` | если фронт на другом домене | Например `https://shop.uz`, без пути. Если фронт и API на одном домене, оставить пустым. |
| `SQLITE_PATH` | — | Путь к файлу базы SQLite. Пусто = `back/db.sqlite3`. В Docker задан в образе: `/data/db.sqlite3`. `DATABASE_URL` больше не используется: если он задан, приложение не запустится (чтобы старый `.env` с PostgreSQL не подключился молча к другой базе). |
| `MEDIA_ROOT` | — | Папка загруженных картинок. Пусто = `back/media`. В Docker: `/data/media`. |
| `TRUSTED_PROXY_COUNT` | — | Сколько прокси перед Django дописывают `X-Forwarded-For`: nginx → gunicorn = `1`, без прокси = `0`. Нужна для лимитов по реальному IP, см. «Безопасность». |
| `SECURE_SSL_REDIRECT` | — | `True` по умолчанию. `False`, если HTTPS-редирект делает nginx или балансировщик. |
| `SERVE_MEDIA` | — | `True` (по умолчанию): Django сам отдаёт `/media/`. `False`, если `/media/` раздаёт nginx (рекомендуется). |
| `MEDIA_URL` | если API на другом домене | Пусто = `/media/`. При API на отдельном домене: `https://api.shop.uz/media/`, тогда адреса картинок в ответах API будут полными. |
| `CACHE_DIR` | — | Каталог файлового кэша для лимитов запросов. По умолчанию системный temp. |
| `ENABLE_DJANGO_ADMIN` | — | Стандартная Django-админка `/dashboard-ctrl-panel/`. По умолчанию выключена в production. |

### Фронтенд

[`Front/.env.example`](Front/.env.example): `VITE_API_URL` задаётся **на этапе сборки** (`npm run build`). Пусто или не задано означает `/api` на том же домене (рекомендуется).

### Фронт и API на разных доменах

Например, `shop.uz` для сайта и `api.shop.uz` для API. Нужны все три настройки:

1. При сборке фронта: `VITE_API_URL=https://api.shop.uz/api`.
2. На бэкенде: `CORS_ALLOWED_ORIGINS=https://shop.uz`.
3. На бэкенде: `MEDIA_URL=https://api.shop.uz/media/`. Без этого картинки будут запрашиваться с домена сайта и не загрузятся.

---

## Docker (рекомендуемый способ)

На сервере нужен только Docker. Репозиторий, compose, nginx, cron и ручные команды не нужны: в одном образе лежат сайт, админ-панель и REST API, а всё остальное контейнер делает сам при запуске.

### Первый запуск на сервере

```bash
docker run -d --name ncf --restart unless-stopped \
  -p 80:8000 \
  -v ncf-data:/data \
  -e ALLOWED_HOSTS=example.uz \
  REGISTRY/ncf:latest

docker logs ncf        # здесь один раз печатаются логин и пароль администратора
```

`80` можно заменить любым свободным портом сервера. Внутри контейнер слушает только порт 8000.

### Обновление

```bash
docker pull REGISTRY/ncf:latest
docker rm -f ncf
# и та же команда docker run, с тем же томом и портом
```

`docker restart ncf` перезапускает уже скачанную версию. Новая версия из реестра появляется только после `docker pull` и нового контейнера. Данные при этом остаются: они в томе `ncf-data`.

Вернуться на прошлую версию: та же команда с тегом даты вместо `latest`, например `REGISTRY/ncf:20261223-1540`. Если новая версия меняла базу, нужна и её копия из `/data/backups`.

### Что контейнер делает сам при каждом запуске

1. Проверяет, что подключён том `/data`. Без него не запускается, чтобы база не пропала при обновлении.
2. Создаёт секретный ключ (`/data/secret_key`), если его ещё нет.
3. Если новая версия меняет базу, сначала сохраняет копию, потом применяет миграции.
4. Создаёт первого администратора, если нет ни одного.
5. Раз в сутки делает копию базы (`/data/backups`, хранятся 14 последних) и чистит старые токены.

Состояние видно в `docker ps`: `healthy` означает, что сайт отвечает и читает базу.

### Настройки (`-e ИМЯ=значение`)

| Переменная | Когда нужна |
|---|---|
| `ALLOWED_HOSTS` | Всегда. Домены сайта через запятую. Если сайт открывают по IP, добавьте и его, иначе ответ `400`. |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Если логин и пароль первого администратора нужно задать самим. Уже созданного администратора они не меняют. |
| `TRUSTED_PROXY_COUNT` | Обычно не нужна. По умолчанию `auto`: адрес посетителя берётся из `X-Forwarded-For`, если запрос пришёл с внутреннего адреса (прокси на сервере, в Docker или в локальной сети), иначе берётся адрес самого соединения. Число прокси укажите, если их несколько или прокси приходит с внешнего адреса. |
| `SECRET_KEY` | Если ключ хранится у вас отдельно. |
| `WEB_CONCURRENCY` | Число процессов, по умолчанию 3. |

Остальные переменные описаны в таблице выше.

**Прокси.** Перед контейнером может стоять любой прокси (Apache, nginx, Traefik). От него нужны две вещи: передавать исходный `Host` (в Apache `ProxyPreserveHost On`), иначе ответ `400`, и `X-Forwarded-For` (Apache добавляет его сам). Проверка: откройте сайт с телефона, в `docker logs ncf` адрес телефона должен стоять первым в строке или последним в поле `fwd=`.

**Переход с docker compose.** Если сайт уже запускали через compose, его данные лежат в томе с именем вида `<папка>_ncf-data`. Найдите его (`docker volume ls`) и подставьте в `-v` вместо `ncf-data`, иначе сайт откроется с пустой базой. Старый контейнер сначала остановите: два контейнера с одной базой работать не должны.

**HTTPS.** Контейнер отдаёт обычный HTTP. Сертификат должен стоять на том, что принимает домен: шлюз, балансировщик, Cloudflare. Без HTTPS пароль администратора идёт по сети открытым текстом.

**Папка вместо тома.** Вместо `ncf-data:/data` можно указать папку сервера: `-v /srv/ncf-data:/data`. Её владельцем должен быть UID 1000: `chown -R 1000:1000 /srv/ncf-data`.

> **Том `ncf-data` содержит всю базу, картинки, копии и ключ.** `docker rm -f ncf` его не трогает. `docker volume rm ncf-data` стирает всё безвозвратно. Копии базы лежат на том же диске, поэтому раз в неделю забирайте их на другую машину: `docker cp ncf:/data ./ncf-data-copy`.

### Поисковики

Заголовки и описания страниц лежат в `back/config/seo.py`, для товаров и разделов они собираются из данных админки. Карта сайта: `/sitemap.xml`, правила для роботов: `/robots.txt`. Адрес сайта в них берётся из первого домена в `ALLOWED_HOSTS`. После запуска добавьте сайт в Google Search Console и Яндекс Вебмастер и укажите там карту сайта.

### Сборка и заливка в реестр

Делается на машине разработчика, где есть репозиторий и Docker:

- Windows: `.\deploy\push-image.ps1 -Registry registry.example.uz:5000`
- Linux/macOS: `./deploy/push-image.sh registry.example.uz:5000`

Скрипт спросит логин и пароль реестра, соберёт образ и зальёт его с двумя тегами: `latest` и дата со временем. Если ошибка `http: server gave HTTP response to HTTPS client`, реестр работает по HTTP: добавьте его в `insecure-registries` (Docker Desktop → Settings → Docker Engine).

### Перед открытием сайта

Программист на сервере:

1. Сервер стоит в Узбекистане. Если за границей, нужны условия ст. 27-1 закона «О персональных данных».
2. Домен открывается по HTTPS.
3. Шестая неверная попытка входа подряд даёт `429`, и в `docker logs` видны настоящие IP посетителей.

Владелец в админ-панели:

1. Сменить пароль в «Профиле».
2. «Настройки»: юридическое название, ИНН, адреса, телефон, email, режим работы.
3. «Страницы»: заполнить места в квадратных скобках в «Политике конфиденциальности» и «Публичной оферте», показать юристу и опубликовать. До публикации политики ссылка в формах открывает «Страница не найдена».
4. У товаров: характеристики «Страна производства», «Изготовитель», «Импортёр», «Гарантия», «Срок службы».

Дата политики записывается вместе с согласием. При новой редакции меняйте дату на странице и `CONSENT_VERSION` в `back/api/legal.py`.

## Production без Docker (пример: Linux + nginx + gunicorn)

Подойдёт любой хостинг. Ниже минимальный вариант на одном сервере, где фронт и API работают на одном домене.

### 1. Бэкенд

```bash
cd back
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

export SECRET_KEY='...' ALLOWED_HOSTS='shop.uz' SQLITE_PATH=/srv/ncf/data/db.sqlite3 \
       TRUSTED_PROXY_COUNT=1 SECURE_SSL_REDIRECT=False SERVE_MEDIA=False

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
python manage.py check --deploy          # допустимо только W008, если HTTPS-редирект делает nginx

gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
```

Для постоянной работы gunicorn запускается как systemd-сервис, например `/etc/systemd/system/ncf.service`:

```ini
[Unit]
Description=NCF Django API
After=network.target

[Service]
User=www-data
WorkingDirectory=/srv/ncf/back
EnvironmentFile=/srv/ncf/back/.env          # KEY=value построчно, по образцу back/.env.example
ExecStart=/srv/ncf/back/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
Restart=always

[Install]
WantedBy=multi-user.target
```

Затем: `systemctl daemon-reload && systemctl enable --now ncf`. У пользователя сервиса должны быть права на запись в `back/media/`.

### 2. Фронтенд

```bash
cd Front
npm ci
npm run build          # результат в Front/dist
```

### 3. nginx

```nginx
server {
    listen 443 ssl;
    http2 on;                            # nginx >= 1.25.1; на старых: listen 443 ssl http2;
    server_name shop.uz;
    # ssl_certificate ...; ssl_certificate_key ...;

    client_max_body_size 12m;            # загрузка картинок до 10 МБ

    root /srv/ncf/Front/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;   # перезаписать, а не дописать к клиентскому
        proxy_set_header X-Forwarded-Proto https;
    }

    location /media/ {
        alias /srv/ncf/back/media/;
        add_header X-Content-Type-Options nosniff;
    }

    location /static/ {                  # статика Django (нужна только для Django-админки)
        alias /srv/ncf/back/staticfiles/;
    }

    # Только если включена стандартная Django-админка (ENABLE_DJANGO_ADMIN=True):
    # location /dashboard-ctrl-panel/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host $host;
    #     proxy_set_header X-Forwarded-For $remote_addr; proxy_set_header X-Forwarded-Proto https; }

    location / {
        try_files $uri $uri/ /index.html;   # SPA: все маршруты Vue отдают index.html
    }
}

server {
    listen 80;
    server_name shop.uz;
    return 301 https://$host$request_uri;
}
```

> ⚠️ **`TRUSTED_PROXY_COUNT` должен точно соответствовать схеме**, иначе лимиты запросов не работают. Значение `auto` подходит, если прокси один и у него внутренний адрес. Иначе укажите число:
> - nginx перед gunicorn и пишет `X-Forwarded-For $remote_addr` (как в примере) → `1`;
> - перед nginx есть ещё балансировщик или CDN → `1` + число этих прокси;
> - gunicorn доступен из интернета напрямую, без прокси → **`0`**. Если оставить `1`, атакующий подставит любой `X-Forwarded-For` и обойдёт лимит перебора паролей.
>
> Проверка после деплоя: 6 неверных попыток входа подряд, каждая с новым заголовком `X-Forwarded-For`, должны дать на шестой ответ `429`.

У пользователя nginx должны быть права на чтение `back/media/` и `Front/dist/`.

> HSTS: в production сайт отдаёт `Strict-Transport-Security` на 1 год с `includeSubDomains` и `preload`. Браузеры после этого заходят на домен и все его поддомены только по HTTPS. Включайте production-режим, когда HTTPS настроен на всех поддоменах; иначе уменьшите `SECURE_HSTS_SECONDS` в `config/settings.py`.

### 4. Обслуживание

- **Резервные копии:** база данных (`python manage.py backup_db --keep 14` по расписанию) и `back/media/` (картинки товаров, брендов, категорий и баннеров; в git их нет).
- **Очистка таблиц токенов:** раз в сутки, например через cron:

  ```bash
  cd /srv/ncf/back && .venv/bin/python manage.py flushexpiredtokens
  ```

### 5. Обновление (повторный деплой)

```bash
cd /srv/ncf && git pull
cd back && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate && .venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ncf
cd ../Front && npm ci && npm run build
```

После первого деплоя этой версии все администраторы должны войти заново: старые токены недействительны.
---

## Тесты и проверки

```bash
cd back
DEBUG=True python manage.py test api config
DEBUG=True python manage.py makemigrations --check --dry-run
pip-audit -r requirements.txt                      # (pip install pip-audit)

cd ../Front
npm run build                                      # включает проверку типов vue-tsc
npm test                                           # тесты утилит (node --test, нужен Node 22.18+)
npm audit --omit=dev                               # зависимости, попадающие в сайт
```

Тесты идут на SQLite (база в памяти). Кэш в тестах всегда в памяти (`config/test_runner.py`).

### Демо-раздел (посмотреть фильтры и страницу товара)

```bash
python manage.py demo_catalog            # раздел «Видеонаблюдение (демо)»: 15 товаров, характеристики, скидки, документы
python manage.py demo_catalog --remove   # удалить всё демо (у демо-данных slug начинается с demo-)
# в Docker: docker exec ncf python manage.py demo_catalog
```

### Стиль кода

```bash
cd back
pip install -r requirements-dev.txt
ruff format .        # оформление (настройки в back/pyproject.toml)
ruff check .         # ошибки и порядок импортов; ruff check --fix . исправит часть сам

cd ../Front
npm run format       # Prettier (.prettierrc.json); проверка без правок: npm run format:check
npm run lint         # ESLint (eslint.config.js): JS, TypeScript, Vue
```

Переводы строк файлов сохраняются как есть (Prettier `endOfLine: auto`, Ruff `line-ending = "auto"`).

---

## Структура

```
back/
  config/            settings.py, urls.py, env.py (чтение переменных окружения), views.py (отдача Vue-сайта в Docker), test_runner.py
  api/
    models.py        товары, категории, бренды, теги, характеристики, заказы, отзывы, вопросы, баннеры
    views.py         публичный API + админский API (/api/admin/...)
    serializers.py
    throttles.py     лимиты запросов по реальному IP
    uploads.py       проверка загружаемых изображений
    validators.py    проверка ссылок баннеров
    auth.py          JWT: только staff, отзыв refresh-токенов
    admin.py         стандартная Django-админка (по умолчанию выключена)
    test_*.py        тесты
Front/
  src/api/           index.ts (публичный API), admin.ts (админ API, JWT)
  src/views/         страницы сайта и админ-панели
docs/superpowers/    аудит безопасности и планы исправлений (история изменений)
```

---

## Безопасность (что уже сделано)

Подробно: `docs/superpowers/` (история аудита; шаги про Render/Netlify там устарели).

- **Без собственного `SECRET_KEY`, при `DEBUG` по умолчанию и без `ALLOWED_HOSTS` production не запустится.** Ключи, когда-либо попадавшие в репозиторий, отклоняются всегда.
- **JWT только для staff:** при входе и при каждом обновлении токена. Refresh-токены ротируются. «Выйти» отзывает refresh-токен. Смена пароля отзывает все сессии и все ранее выданные access-токены.
- **Лимиты по реальному IP:** вход 5 в час; отзывы, вопросы и сообщения вместе 30 в час; заказы 20 в час. Подмена `X-Forwarded-For` не обходит лимиты, если `TRUSTED_PROXY_COUNT` задан верно.
- **Заказы:** цена, название и артикул берутся из каталога на сервере, а не от клиента. Не больше 50 позиций, количество от 1 до 999.
- **Отзывы и вопросы** появляются на сайте только после публикации в админ-панели. Длина текстов ограничена.
- **Загрузка картинок:** проверка по содержимому (JPEG, PNG, GIF, WebP; до 10 МБ и 60 Мп), случайные имена файлов, SVG и HTML запрещены. Загружать может только staff.
- **CSV-экспорт заказов** экранирует формулы Excel.
- **Ссылки баннеров:** только `http(s)`, `mailto`, `tel`, `tg`, `viber` или относительные.
- **Зависимости:** `pip-audit` чистый; `npm audit --omit=dev` чистый. Остаётся уязвимость dev-сервера Vite/esbuild (`npm run dev`). На собранный сайт она не влияет, исправляется обновлением Vite до новой мажорной версии.

### Известные ограничения

- Тексты «О нас», новостей, брендов и описаний товаров — обычный текст из полей админки: при выводе HTML экранируется (`Front/src/utils/richText.ts`), сохраняются только переносы строк. HTML-разметка, введённая в эти поля, показывается как текст и не выполняется.
- Медиафайлы (`/data/media` в Docker) удаляются с диска вместе с записью или при замене картинки (`back/api/signals.py`).
- Медиафайлы хранятся на локальном диске (`back/media/`, в Docker — том `ncf-data`). При нескольких серверах нужно общее хранилище (S3 и т.п.).
- Стандартная Django-админка не ограничивает число попыток входа, поэтому в production она выключена (`ENABLE_DJANGO_ADMIN=False`).
