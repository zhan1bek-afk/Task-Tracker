FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Статические файлы собираются на этапе сборки образа (раздаёт их WhiteNoise).
RUN python manage.py collectstatic --noinput

RUN useradd --no-create-home --shell /usr/sbin/nologin app && chown -R app:app /app
USER app

EXPOSE 8000

# Миграции -> (необязательно) демо-данные -> gunicorn.
CMD ["sh", "-c", "python manage.py migrate --noinput && if [ \"$SEED_DEMO\" = \"1\" ]; then python manage.py seed_demo; fi && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3"]
