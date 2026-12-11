# Чек-лист соответствия заданию № 2

> **Важно про проверку.** Код проверен линтером (`ruff check`, `ruff format --check` — без замечаний) и
> компиляцией Python. **Тесты Django в среде разработки не запускались**: там не был установлен Django и
> не было доступа к установке пакетов. Миграции написаны вручную, а не созданы `makemigrations`.
> Поэтому первым делом на вашем компьютере выполните:
>
> ```bash
> pip install -r requirements.txt
> python manage.py makemigrations --check --dry-run   # не должно быть изменений
> python manage.py test -v 2
> ```
>
> Если что-то упадёт — это нужно исправить до защиты; результат прогона тестов в отчёт вставляйте только настоящий.

Статус «Реализовано» означает «код написан»; «Проверено» — только то, что действительно было запущено.

## Функционал

| № | Требование | Где реализовано | Статус |
|---|-----------|-----------------|--------|
| 1 | Регистрация | `accounts/views.py` `RegisterView`, `accounts/forms.py` | Реализовано |
| 2 | Вход и выход | `accounts/urls.py` (`LoginView`, `LogoutView`) | Реализовано |
| 3 | CRUD проектов | `projects/views.py` | Реализовано |
| 4 | CRUD задач | `tasks/views.py` | Реализовано |
| 5 | Назначение задач | поле `assignee`, `TaskForm`, `tasks/services.py` | Реализовано |
| 6 | Статусы To Do / In Progress / Done | `Task.Status` | Реализовано |
| 7 | Описание, название, срок, дата создания | модель `Task` | Реализовано |
| 8 | Личный кабинет | `accounts` `ProfileView`, `ProfileEditView` | Реализовано |
| 9 | Страница проектов | `ProjectListView` | Реализовано |
| 10 | Страница «Мои задачи» | `TaskListView` | Реализовано |
| 11 | Смена статуса | `TaskStatusUpdateView`, `_status_form.html` | Реализовано |
| 12 | Роли пользователь / менеджер | группа `Managers`, `common/roles.py` | Реализовано |

## Требования преподавателя

| Блок | Требование | Реализация | Статус |
|------|-----------|------------|--------|
| ORM | Модели `Project`, `Task`, FK, M2M | `projects/models.py`, `tasks/models.py` | Реализовано |
| ORM | Миграции | `*/migrations/0001_initial.py` (написаны вручную) | Реализовано, требует `makemigrations --check` |
| CBV | ListView, DetailView, CreateView, UpdateView, DeleteView | `projects/views.py`, `tasks/views.py` | Реализовано |
| CBV | ModelForm | `ProjectForm`, `TaskForm`, `ProfileForm` | Реализовано |
| Безопасность | `LoginRequiredMixin` | все представления, кроме входа и регистрации | Реализовано |
| Безопасность | `PermissionRequiredMixin` для менеджера | создание, изменение, удаление проектов | Реализовано |
| Безопасность | Пользователь видит только свои задачи | `Task.objects.visible_to(request.user)` | Реализовано |
| Безопасность | Фильтрация queryset по `request.user` | `visible_to`, `involving`, `editable_by` | Реализовано |
| Безопасность | Нет IDOR | чужой ID → 404 (представления и API) | Реализовано |
| API | DRF, сериализаторы | `api/serializers.py` | Реализовано |
| API | `ModelViewSet`, `DefaultRouter` | `api/views.py`, `api/urls.py` | Реализовано |
| API | Права доступа | `DjangoModelPermissions`, `TaskPermission` | Реализовано |
| API | Browsable API | `BrowsableAPIRenderer`, вход `/api/auth/` | Реализовано |
| Тесты | Модели, представления, регистрация/вход, CRUD, права | `*/tests/` | Написаны, **не запускались** |
| Тесты | Тест «чужая задача по ID» | `tasks/tests/test_views.py::test_idor_user_cannot_open_foreign_task_by_id` | Написан, **не запускался** |
| Тесты | API через `APITestCase` | `api/tests/test_api.py` | Написаны, **не запускались** |
| Docker | Dockerfile, compose, `docker compose up` | `Dockerfile`, `docker-compose.yml` | Написаны, **не собирались** |
| Docker | Переменные окружения | `.env.example`, значения по умолчанию в compose | Реализовано |
| CI/CD | GitHub Actions: тесты при push | `.github/workflows/ci.yml` | Написан, **не запускался** |
| CI/CD | ruff | задание `lint`, `pyproject.toml` | `ruff` локально проходит без замечаний |
| CI/CD | Сборка Docker-образа | задание `docker` | Написано, **не запускалось** |

## Прочее

| Требование | Статус |
|-----------|--------|
| Интерфейс: боковая панель, карточки проектов, таблица задач, цветные статусы, светлая/тёмная тема | Реализовано (визуально не проверялось в браузере) |
| README, инструкции установки, запуска, Docker, API, тестов, GitHub Actions | `README.md` |
| Распределение ролей и порядок слияния | `docs/TEAM.md` |
| План защиты на 5 минут и список скриншотов | `docs/DEFENSE.md` |
