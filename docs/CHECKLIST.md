# Чек-лист соответствия заданию № 2

## Что было проверено

| Проверка | Результат |
|----------|-----------|
| `python manage.py makemigrations --check --dry-run` | изменений нет, миграции соответствуют моделям |
| `python manage.py test` (локально) | все тесты проходят (`OK`); в коде 92 тестовых метода |
| `ruff check .` и `ruff format --check .` | замечаний нет |
| Ручная проверка сайта в браузере | вход, роли, создание проекта и задачи, смена статуса, 403 для обычного пользователя, 404 для чужой задачи, REST API, тёмная тема — ошибок не обнаружено |
| `docker compose up --build` | образ собирается, миграции и демо-данные применяются, сайт открывается на http://localhost:8000 |
| GitHub Actions (`.github/workflows/ci.yml`) | задания Ruff, Тесты Django и Сборка Docker-образа завершились успешно |

## Функционал

| № | Требование | Где реализовано |
|---|-----------|-----------------|
| 1 | Регистрация | `accounts/views.py` `RegisterView`, `accounts/forms.py` |
| 2 | Вход и выход | `accounts/urls.py` (`LoginView`, `LogoutView`) |
| 3 | CRUD проектов | `projects/views.py` |
| 4 | CRUD задач | `tasks/views.py` |
| 5 | Назначение задач | поле `assignee`, `TaskForm`, `tasks/services.py` |
| 6 | Статусы To Do / In Progress / Done | `Task.Status` |
| 7 | Описание, название, срок, дата создания | модель `Task` |
| 8 | Личный кабинет | `accounts` `ProfileView`, `ProfileEditView` |
| 9 | Страница проектов | `ProjectListView` |
| 10 | Страница «Мои задачи» | `TaskListView` |
| 11 | Смена статуса | `TaskStatusUpdateView`, `_status_form.html` |
| 12 | Роли пользователь / менеджер | группа `Managers`, `common/roles.py` |

## Требования преподавателя

| Блок | Требование | Реализация |
|------|-----------|------------|
| ORM | Модели `Project`, `Task`, FK, M2M | `projects/models.py`, `tasks/models.py` |
| ORM | Миграции | `*/migrations/0001_initial.py` |
| CBV | ListView, DetailView, CreateView, UpdateView, DeleteView | `projects/views.py`, `tasks/views.py` |
| CBV | ModelForm | `ProjectForm`, `TaskForm`, `ProfileForm` |
| Безопасность | `LoginRequiredMixin` | все представления, кроме входа и регистрации |
| Безопасность | `PermissionRequiredMixin` для менеджера | создание, изменение, удаление проектов |
| Безопасность | Пользователь видит только свои задачи | `Task.objects.visible_to(request.user)` |
| Безопасность | Фильтрация queryset по `request.user` | `visible_to`, `involving`, `editable_by` |
| Безопасность | Нет IDOR | чужой ID → 404 (представления и API) |
| API | DRF, сериализаторы | `api/serializers.py` |
| API | `ModelViewSet`, `DefaultRouter` | `api/views.py`, `api/urls.py` |
| API | Права доступа | `DjangoModelPermissions`, `TaskPermission` |
| API | Browsable API | `BrowsableAPIRenderer`, вход `/api/auth/` |
| Тесты | Модели, представления, регистрация/вход, CRUD, права | `*/tests/` |
| Тесты | Тест «чужая задача по ID» | `tasks/tests/test_views.py::test_idor_user_cannot_open_foreign_task_by_id` |
| Тесты | API через `APITestCase` | `api/tests/test_api.py` |
| Docker | Dockerfile, compose, `docker compose up` | `Dockerfile`, `docker-compose.yml` |
| Docker | Переменные окружения | `.env.example`, значения по умолчанию в compose |
| CI/CD | GitHub Actions: тесты при push | `.github/workflows/ci.yml` |
| CI/CD | ruff | задание `lint`, `pyproject.toml` |
| CI/CD | Сборка Docker-образа | задание `docker` |

## Прочее

| Требование | Где |
|-----------|-----|
| Интерфейс: боковая панель, карточки проектов, таблица задач, цветные статусы, светлая/тёмная тема | `templates/`, `static/` |
| README, инструкции установки, запуска, Docker, API, тестов, GitHub Actions | `README.md` |
| Распределение ролей и порядок слияния | `docs/TEAM.md` |
| План защиты на 5 минут и список скриншотов | `docs/DEFENSE.md` |
