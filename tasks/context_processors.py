from tasks.models import Task


def task_statuses(request):
    """Делает список статусов доступным во всех шаблонах."""
    return {"status_choices": Task.Status.choices}
