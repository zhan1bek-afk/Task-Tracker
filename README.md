# Task Tracker — трекер задач для команды

Учебный командный проект (задание № 2) для курса «Backend-разработка на Django».
Пользователи создают проекты, ставят задачи, назначают исполнителей и меняют статусы
**To Do → In Progress → Done**. Есть роли «Пользователь» и «Менеджер», REST API,
тесты, Docker и CI на GitHub Actions.

**Стек:** Python 3.12, Django 5.2, Django REST Framework 3.16, PostgreSQL (в Docker) / SQLite (локально),
WhiteNoise, Gunicorn, ruff.

---

## 1. Быстрый старт через Docker (одна команда)

## Команда

| Участник | Обязанности |
|----------|-------------|
| Таниев Расул | Архитектура проекта, Django ORM, модели и база данных |
| Жанибек Нурбакыт | Интерфейс, шаблоны, формы, регистрация и авторизация |
| Мурат Нурсат | REST API, тестирование, Docker, GitHub Actions |

---
```bash
docker compose up --build
```

Откройте <http://localhost:8000>. При старте контейнер сам применяет миграции и создаёт демо-данные
(`SEED_DEMO=1`). Демо-пользователи (пароль у всех `demo12345`):

| Логин     | Роль                                   |
|-----------|----------------------------------------|
| `manager` | Менеджер                               |
| `alice`   | Обычный пользователь (участник проекта) |
| `bob`     | Обычный пользователь (участник проекта) |
| `admin`   | Суперпользователь (/admin/)            |

Остановить: `docker compose down` (данные БД сохраняются в томе; `docker compose down -v` — удалить и их).

Переменные окружения необязательны: значения по умолчанию заданы в `docker-compose.yml`.
Чтобы изменить их, скопируйте `.env.example` в `.env` и отредактируйте. **Демо-пароли и секретный ключ
по умолчанию нужны только для обучения** — для реального развёртывания смените их и поставьте `SEED_DEMO=0`.

## 2. Локальный запуск (без Docker)

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate        Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # демо-данные (по желанию)
python manage.py runserver
```

Без переменных `POSTGRES_*` проект использует SQLite (`db.sqlite3`). Нужен Python 3.10+ (рекомендуется 3.12).

Свой суперпользователь: `python manage.py createsuperuser`.

### Как сделать пользователя менеджером
Роль «Менеджер» — это группа `Managers` (создаётся автоматически после `migrate`) с правами на проекты и задачи.
Откройте `/admin/` → Пользователи → выберите пользователя → добавьте в группу **Managers**.
Новые пользователи при регистрации получают обычную роль.

## 3. Тесты и качество кода

```bash
python manage.py test           # все тесты
python manage.py test tasks     # тесты одного приложения
python manage.py test -v 2      # подробный вывод

pip install ruff
ruff check .                    # линтер
ruff format --check .           # проверка форматирования (ruff format . — исправить)
```

Что покрыто: модели, представления, регистрация/вход/выход, CRUD проектов и задач, разграничение прав,
IDOR (пользователь открывает/меняет/удаляет чужую задачу по ID → 404), REST API (`APITestCase`).

Если вы меняли модели, проверьте, что миграции актуальны: `python manage.py makemigrations --check --dry-run`.

## 4. Права доступа

| Действие                                  | Обычный пользователь                   | Менеджер              |
|-------------------------------------------|----------------------------------------|-----------------------|
| Видеть проекты                            | свои (владелец / участник)             | все                   |
| Создавать, менять, удалять проекты        | нет (403)                              | да (`PermissionRequiredMixin`) |
| Видеть задачи                             | назначенные ему или созданные им       | все                   |
| Создавать задачи                          | в доступных ему проектах               | в любых проектах      |
| Редактировать / удалять задачи            | только созданные им                    | любые                 |
| Менять статус задачи                      | у видимых ему задач                    | у любых               |

Защита от IDOR: queryset каждого представления фильтруется по `request.user`
(`Task.objects.visible_to(user)`, `Task.objects.editable_by(user)`), поэтому чужая задача по прямому ID даёт **404**,
а не данные. Формы и сериализаторы тоже ограничивают выбор проектов и исполнителей.

## 5. REST API

Базовый адрес: `/api/`. Browsable API: откройте любой адрес в браузере; вход — `/api/auth/login/`.
Аутентификация: сессия или HTTP Basic.

| Метод                 | URL                      | Описание                                                  |
|-----------------------|--------------------------|-----------------------------------------------------------|
| GET                   | `/api/`                  | корень API                                                |
| GET, POST             | `/api/projects/`         | список / создание проекта (POST — только менеджер)        |
| GET, PUT, PATCH, DELETE | `/api/projects/{id}/`  | проект (изменение и удаление — только менеджер)           |
| GET, POST             | `/api/tasks/`            | список видимых задач / создание                           |
| GET, PUT, PATCH, DELETE | `/api/tasks/{id}/`     | задача (изменять и удалять: менеджер или автор)           |
| POST                  | `/api/tasks/{id}/status/` | смена статуса: `{"status": "todo" \| "in_progress" \| "done"}` |

Пример:

```bash
curl -u alice:demo12345 http://localhost:8000/api/tasks/
curl -u alice:demo12345 -X POST -H "Content-Type: application/json" \
     -d '{"status": "done"}' http://localhost:8000/api/tasks/1/status/
```

## 6. GitHub Actions

Файл `.github/workflows/ci.yml` запускается при каждом `push` и `pull_request` и выполняет три задания:

1. **lint** — `ruff check .` и `ruff format --check .`;
2. **test** — установка зависимостей, `manage.py check`, `manage.py test`;
3. **docker** — `docker build` образа и проверка `docker compose config` (после успешных lint и test).

Настройка: создайте репозиторий на GitHub, выполните `git push` — вкладка **Actions** покажет запуск.
Никаких секретов не требуется. Чтобы нельзя было влить код с красным CI: Settings → Branches →
Branch protection rule для `main` → *Require status checks to pass* (выберите lint, test, docker).

## 7. Структура проекта

```
task_tracker/
├── manage.py
├── requirements.txt
├── pyproject.toml              # настройки ruff
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .github/workflows/ci.yml    # GitHub Actions
├── config/                     # настройки, корневые URL, wsgi/asgi
├── common/                     # роли (is_manager), миксин стилей форм, помощники для тестов
├── accounts/                   # регистрация, вход/выход, личный кабинет, группа «Менеджеры», seed_demo
├── projects/                   # модель Project, CBV, формы
├── tasks/                      # модель Task, CBV, формы, смена статуса
├── api/                        # DRF: сериализаторы, ViewSet'ы, права, роутер
├── templates/                  # base.html (боковая панель), страницы приложений, 403/404
├── static/                     # css/style.css (светлая/тёмная тема), js/app.js
└── docs/                       # распределение ролей, план защиты, чек-лист
```

Каждое приложение с тестами хранит их в папке `tests/` (`test_models.py`, `test_views.py` и т. д.).

## 8. Документация для команды

- [docs/TEAM.md](docs/TEAM.md) — распределение обязанностей и порядок слияния веток через GitHub;
- [docs/DEFENSE.md](docs/DEFENSE.md) — сценарий демонстрации на 5 минут и список скриншотов;
- [docs/CHECKLIST.md](docs/CHECKLIST.md) — чек-лист соответствия требованиям задания.
