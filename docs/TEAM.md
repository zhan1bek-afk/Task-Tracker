# Распределение работы и порядок слияния через GitHub

## Жанибек Нурбакыт — основной разработчик: архитектура, модели, права доступа, CBV и REST API
- `config/` (настройки, URL), структура приложений, `common/roles.py`;
- модели `Project` и `Task`, связи `ForeignKey` / `ManyToManyField`, миграции (`projects/`, `tasks/`);
- кастомные queryset-методы `visible_to`, `involving`, `editable_by` (основа защиты от IDOR);
- группа «Менеджеры» и её права (`accounts/setup.py`), команда `seed_demo`, админ-панель;
- CBV `projects/views.py` и `tasks/views.py` (`LoginRequiredMixin`, `PermissionRequiredMixin`), формы;
- приложение `accounts` (регистрация, вход/выход, личный кабинет);
- приложение `api/` (сериализаторы, `ModelViewSet`, `DefaultRouter`, права, Browsable API);
- README, пояснительная записка, итоговая сборка репозитория и ведение защиты.

## Таниев Расул — интерфейс
- `templates/`, `static/` (боковая панель, карточки проектов, таблица задач, цветные статусы, тёмная тема);
- страницы ошибок 403 и 404.

## Мурат Нурсат — тестирование
- все тесты (`*/tests/`), включая тест IDOR («пользователь A открывает задачу пользователя B») и `APITestCase`.

## Отаров Амирхан — Docker и CI
- `Dockerfile`, `docker-compose.yml`, `.env.example`, `.dockerignore`;
- `.github/workflows/ci.yml` (ruff, тесты, сборка Docker-образа), настройка ruff (`pyproject.toml`).

## Порядок работы в GitHub

1. Жанибек Нурбакыт создаёт репозиторий, коммитит каркас проекта (`config`, `common`, модели, миграции) в ветку `main`
   и добавляет остальных в коллабораторы.
2. Каждый работает в своей ветке от актуального `main`:
   `feature/core-api` (Нурбакыт), `feature/ui` (Расул), `feature/tests` (Нурсат), `feature/docker-ci` (Амирхан).
3. Небольшие коммиты с понятными сообщениями (`Add Task model`, `Add login template`).
4. Слияние — только через Pull Request; минимум одно ревью от другого участника; CI должен быть зелёным.
5. Рекомендуемый порядок слияния:
   1. **PR Нурбакыта** (модели, права, представления, API) — от него зависят все остальные;
   2. **PR Расула** (интерфейс) — после `git pull origin main`;
   3. **PR Амирхана** (Docker и CI);
   4. **PR Нурсата** (тесты) — последним, чтобы тесты проверяли итоговый код.
6. Перед каждым PR: `git pull origin main`, `ruff check .`, `ruff format .`, `python manage.py test`.
7. После слияния всех PR — тег `v1.0` и финальная проверка `docker compose up --build` на чистом клоне.
