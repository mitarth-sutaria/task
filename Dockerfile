FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --upgrade pip

# Copy project files
COPY pyproject.toml /app/

# Install Python dependencies from pyproject.toml
RUN pip install Django==4.2.7 \
    djangorestframework>=3.14.0 \
    psycopg2-binary>=2.9.9 \
    python-decouple>=3.8 \
    gunicorn>=21.2.0 \
    django-cors-headers>=4.3.0

# Copy app code
COPY . /app/

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
