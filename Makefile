.PHONY: up down shell migrate seed test lint createsuperuser celery-logs beat-logs

up:
	docker-compose up -d

down:
	docker-compose down

shell:
	docker-compose exec web python manage.py shell

migrate:
	docker-compose exec web python manage.py makemigrations
	docker-compose exec web python manage.py migrate

seed:
	docker-compose exec web python manage.py loaddata platforms

test:
	docker-compose exec web pytest --cov=. --cov-report=term-missing -v

lint:
	docker-compose exec web black .
	docker-compose exec web flake8 .

createsuperuser:
	docker-compose exec web python manage.py createsuperuser

celery-logs:
	docker-compose logs -f celery_worker

beat-logs:
	docker-compose logs -f celery_beat
