FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --system --user-group olympiades

COPY --chown=olympiades:olympiades . .
RUN mkdir -p /app/staticfiles /app/cache_django \
    && chown olympiades:olympiades /app/staticfiles /app/cache_django

USER olympiades

CMD ["sh", "-c", "python manage.py collectstatic --noinput && exec gunicorn olympiadesnsi.wsgi:application --bind 0.0.0.0:8000 --workers 3"]