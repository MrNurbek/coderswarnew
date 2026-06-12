# Coders War Backend - quick commands

.PHONY: install migrate seed seed-content superuser run run-asgi worker beat test collectstatic check-prod setup
.PHONY: build up down restart logs logs-worker logs-beat ps shell dbshell dc-migrate dc-seed dc-superuser dc-check-prod deploy first-deploy

install:
	pip install -r requirements.txt

migrate:
	python manage.py makemigrations
	python manage.py migrate

seed:
	python manage.py seed_coderswar
	python manage.py seed_semester1_content

seed-content:
	python manage.py seed_coderswar --skip-game
	python manage.py seed_semester1_content

superuser:
	python manage.py createsuperuser

run:
	python manage.py runserver 0.0.0.0:8000

run-asgi:
	daphne -b 0.0.0.0 -p 8000 config.asgi:application

worker:
	celery -A config worker --loglevel=info

beat:
	celery -A config beat --loglevel=info

test:
	python manage.py test

collectstatic:
	python manage.py collectstatic --noinput

check-prod:
	python manage.py check --deploy
	python manage.py check_production_config

setup: install migrate seed superuser
	@echo "Loyiha tayyor. 'make run' bilan ishga tushiring."

build:
	docker compose --env-file .env.production build

up:
	docker compose --env-file .env.production up -d

down:
	docker compose down

restart:
	docker compose --env-file .env.production up -d --build

logs:
	docker compose logs -f web nginx

logs-worker:
	docker compose logs -f worker

logs-beat:
	docker compose logs -f beat

ps:
	docker compose ps

shell:
	docker compose exec web python manage.py shell

dbshell:
	docker compose exec web python manage.py dbshell

dc-migrate:
	docker compose exec web python manage.py migrate

dc-seed:
	docker compose exec web python manage.py seed_coderswar
	docker compose exec web python manage.py seed_semester1_content

dc-superuser:
	docker compose exec web python manage.py createsuperuser

dc-check-prod:
	docker compose exec web python manage.py check --deploy
	docker compose exec web python manage.py check_production_config

deploy:
	bash deploy.sh

first-deploy:
	bash deploy.sh --first-run
