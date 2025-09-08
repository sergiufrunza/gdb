## Requirements

- Docker & Docker Compose
- Python 3.12+

---
## Start the application local
copy `.env-example` to `.env`
copy `docker-compose-example.yml` to `docker-compose.yml`
```bash
docker compose up -d --build postgres
poetry config --local virtualenvs.in-project true
source .venv/bin/activate
make migrations
make user
make load-data
make run-app
```
## Start the application with Docker Compose

copy `docker-compose-example.yml` to `docker-compose.yml`

```bash
docker compose up -d --build
```

This command builds and starts the following services:

- `postgres` – PostgreSQL database container
- `app` – Django API container (served via Gunicorn on port 8000)

---

## Running Tests & Code Checks

### Run all tests

```bash
make tests
```

> Runs the Django test suite.

### Linting & formatting check

```bash
make check
```

> Runs code style checks using tools like `ruff`.

---

## Load Sample Data (20 Products, 60 Prices)

To populate the database with sample data for testing:

1. Access the Django container:

```bash
docker compose exec app sh
```

2. make migrations and migrate

```bash
make migrations
```
3. Run the sample data script
```bash
make ser
make load-data
```
