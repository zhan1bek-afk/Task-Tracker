# Распределение работы и порядок слияния через GitHub

## Таниев Расул — архитектура, ORM, модели и база данных
- `config/` (настройки, URL), структура приложений, `common/roles.py`;
- модели `Project` и `Task`, связи `ForeignKey` / `ManyToManyField`, миграции (`projects/`, `tasks/`);
- кастомные queryset-методы `visible_to`, `involving`, `editable_by` (основа защиты от IDOR);
- группа «Менеджеры» и её права (`accounts/setup.py`), команда `seed_demo`;
- админ-панель (`admin.py`).

## Жанибек Нурбакыт — интерфейс, шаблоны, формы, регистрация и вход
- `templates/`, `static/` (боковая панель, карточки проектов, таблица задач, цветные статусы, тёмная тема);
- формы `ProjectForm`, `TaskForm`, `RegisterForm`, `ProfileForm`;
- приложение `accounts` (регистрация, вход/выход, личный кабинет);
- CBV `projects/views.py` и `tasks/views.py` (`LoginRequiredMixin`, `PermissionRequiredMixin`) — совместно с участником 1.

## Мурат Нурсат — REST API, тесты, Docker, CI
- приложение `api/` (сериализаторы, `ModelViewSet`, `DefaultRouter`, права, Browsable API);
- все тесты (`*/tests/`), включая тест IDOR и `APITestCase`;
- `Dockerfile`, `docker-compose.yml`, `.env.example`;
- `.github/workflows/ci.yml`, настройка ruff (`pyproject.toml`).

## Порядок работы в GitHub

1. Участник 1 создаёт репозиторий, коммитит каркас проекта (`config`, `common`, модели, миграции) в ветку `main`
   и добавляет остальных в коллабораторы.
2. Каждый работает в своей ветке от актуального `main`:
   `feature/models-architecture`, `feature/ui-auth`, `feature/api-tests-docker`.
3. Небольшие коммиты с понятными сообщениями (`Add Task model`, `Add login template`).
4. Слияние — только через Pull Request; минимум одно ревью от другого участника; CI должен быть зелёным.
5. Рекомендуемый порядок слияния:
   1. **PR участника 1** (модели и конфигурация) — от него зависят все остальные;
   2. **PR участника 2** (интерфейс и формы) — после `git pull origin main` и разрешения конфликтов;
   3. **PR участника 3** (API, тесты, Docker, CI) — последним, чтобы тесты проверяли итоговый код.
6. Перед каждым PR: `git pull origin main`, `ruff check .`, `ruff format .`, `python manage.py test`.
7. После слияния всех PR — тег `v1.0` и финальная проверка `docker compose up --build` на чистом клоне.

Совет: договоритесь, что общие файлы (`config/settings.py`, `config/urls.py`) правит только участник 1,
а остальные просят изменения через него — так будет меньше конфликтов.
