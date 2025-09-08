FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*
COPY poetry.lock pyproject.toml ./
RUN pip install poetry==2.1.4 && poetry config virtualenvs.in-project false

RUN poetry install --no-root --only main --no-interaction --no-ansi
COPY . .