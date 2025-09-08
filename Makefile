.PHONY: format lint check migrations tests run-app load-data user

format:
	poetry run ruff format .
	poetry run ruff check . --select I,F401 --fix

lint:
	poetry run mypy .
	poetry run ruff check .

check: format lint

tests:
	poetry run python manage.py test tests -v 2

migrations:
	poetry run python manage.py makemigrations
	poetry run python manage.py migrate

run-app:
	poetry run python manage.py runserver

load-data:
	poetry run python manage.py shell < load_sample_data.py
user:
	poetry run python manage.py createsuperuser