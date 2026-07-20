# Verse News – Makefile
# Common commands for development and production.
# Usage:  make <target>

.PHONY: help dev dev-build dev-stop dev-logs prod prod-build prod-stop \
        prod-logs shell migrate collectstatic superuser backup lint test \
        cert clean

# ── Colours ───────────────────────────────────────────────────────
GREEN  := \033[0;32m
YELLOW := \033[0;33m
RESET  := \033[0m

help: ## Show this help
	@echo ""
	@echo "  $(GREEN)Verse News$(RESET) – available targets:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-22s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ── Development ───────────────────────────────────────────────────
dev: ## Start development stack (docker-compose.yml)
	docker compose up -d
	@echo "  $(GREEN)Dev server:$(RESET) http://localhost"

dev-build: ## Rebuild and start development stack
	docker compose up -d --build

dev-stop: ## Stop development stack
	docker compose down

dev-logs: ## Tail development logs
	docker compose logs -f

# ── Production ────────────────────────────────────────────────────
prod: ## Start production stack (docker-compose.prod.yml)
	docker compose -f docker-compose.prod.yml up -d

prod-build: ## Build and start production stack
	docker compose -f docker-compose.prod.yml up -d --build

prod-stop: ## Stop production stack
	docker compose -f docker-compose.prod.yml down

prod-logs: ## Tail production logs
	docker compose -f docker-compose.prod.yml logs -f

prod-deploy: ## Pull latest image and restart web (zero-downtime)
	docker compose -f docker-compose.prod.yml pull web
	docker compose -f docker-compose.prod.yml up -d web

# ── Django management ─────────────────────────────────────────────
shell: ## Open Django shell (production)
	docker compose -f docker-compose.prod.yml exec web python manage.py shell

shell-dev: ## Open Django shell (development)
	docker compose exec web python manage.py shell

migrate: ## Run migrations (production)
	docker compose -f docker-compose.prod.yml exec web python manage.py migrate --noinput

migrate-dev: ## Run migrations (development)
	docker compose exec web python manage.py migrate --noinput

collectstatic: ## Collect static files (production)
	docker compose -f docker-compose.prod.yml exec web \
	  python manage.py collectstatic --noinput --clear

superuser: ## Create Django superuser (production)
	docker compose -f docker-compose.prod.yml exec web \
	  python manage.py createsuperuser

check: ## Run Django system check (production)
	docker compose -f docker-compose.prod.yml exec web \
	  python manage.py check --deploy

# ── Database ──────────────────────────────────────────────────────
backup: ## Backup production database to ./backups/
	@mkdir -p backups
	docker compose -f docker-compose.prod.yml exec -T db \
	  pg_dump -U $${DB_USER:-versenews_user} $${DB_NAME:-versenews_db} \
	  | gzip > backups/db_$(shell date +%Y%m%d_%H%M%S).sql.gz
	@echo "  $(GREEN)Backup saved to backups/$(RESET)"

# ── TLS ───────────────────────────────────────────────────────────
cert: ## Issue/renew Let's Encrypt certificate (set DOMAIN= and EMAIL=)
	@chmod +x deploy/certbot-init.sh
	./deploy/certbot-init.sh

cert-renew: ## Force certificate renewal
	docker compose -f docker-compose.prod.yml run --rm certbot renew --force-renewal
	docker compose -f docker-compose.prod.yml exec nginx nginx -s reload

# ── Code quality ──────────────────────────────────────────────────
lint: ## Run flake8
	flake8 . --exclude=migrations,staticfiles,media,.venv,venv \
	  --max-line-length=120 --extend-ignore=E501,W503

test: ## Run Django tests
	DJANGO_SETTINGS_MODULE=versenews.settings.development \
	python manage.py test --verbosity=2

# ── Cleanup ───────────────────────────────────────────────────────
clean: ## Remove Python cache files
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	find . -name "*.pyo" -delete
	@echo "  $(GREEN)Cache cleaned$(RESET)"

clean-docker: ## Remove stopped containers and dangling images
	docker system prune -f
