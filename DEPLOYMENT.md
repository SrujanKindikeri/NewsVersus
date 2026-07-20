# Verse News – Deployment Guide

Complete production deployment guide covering all supported platforms.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Prerequisites](#prerequisites)
3. [Environment Variables](#environment-variables)
4. [Quick Start (Any Platform)](#quick-start-any-platform)
5. [Platform: VPS / Ubuntu](#platform-vps--ubuntu-digitalocean-aws-ec2-hetzner)
6. [Platform: Railway](#platform-railway)
7. [Platform: Render](#platform-render)
8. [Platform: DigitalOcean App Platform](#platform-digitalocean-app-platform)
9. [Platform: AWS (EC2 + ECR)](#platform-aws-ec2--ecr)
10. [TLS / SSL Certificate](#tls--ssl-certificate)
11. [CI/CD with GitHub Actions](#cicd-with-github-actions)
12. [Database Backups](#database-backups)
13. [Monitoring & Logs](#monitoring--logs)
14. [Scaling](#scaling)
15. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

```
Internet
   │
   ▼
┌──────────────────────────────────┐
│  Nginx (80/443)                  │  Rate-limiting, gzip, TLS termination
│  Static/media served directly    │  Cache-Control headers
└────────────┬─────────────────────┘
             │ proxy_pass :8000
             ▼
┌──────────────────────────────────┐
│  Gunicorn (3–9 sync workers)     │  WSGI server, worker recycling
│  versenews.wsgi:application      │
└────────────┬─────────────────────┘
             │ Django ORM
             ▼
┌──────────────────────────────────┐
│  PostgreSQL 16                   │  Primary database
└──────────────────────────────────┘

Volumes:
  postgres_data  → DB files
  static_volume  → /app/staticfiles (collectstatic output)
  media_volume   → /app/media (user uploads)
  certbot_conf   → /etc/letsencrypt (TLS certs)
```

---

## Prerequisites

| Tool | Minimum version | Install |
|------|----------------|---------|
| Docker | 24.x | https://docs.docker.com/get-docker/ |
| Docker Compose plugin | 2.x | bundled with Docker Desktop |
| Git | any | https://git-scm.com |

For VPS deployments run `deploy/vps-setup.sh` — it installs everything automatically.

---

## Environment Variables

Copy `.env.example` and fill in every value marked **required**:

```bash
cp .env.example .env.prod
nano .env.prod          # or your preferred editor
```

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | 50-char random string. Generate: `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| `ALLOWED_HOSTS` | ✅ | Comma-separated: `versenews.com,www.versenews.com` |
| `DB_PASSWORD` | ✅ | Strong Postgres password |
| `SITE_DOMAIN` | ✅ | Your bare domain: `versenews.com` |
| `DEBUG` | ✅ | Must be `False` in production |
| `EMAIL_HOST_USER` | ✅ | SMTP sender address |
| `EMAIL_HOST_PASSWORD` | ✅ | SMTP app password |
| `GOOGLE_ANALYTICS_ID` | — | GA4 Measurement ID e.g. `G-XXXXXXXXXX` |
| `REDIS_URL` | — | Enables caching e.g. `redis://redis:6379/0` |
| `DJANGO_SUPERUSER_*` | — | Auto-creates admin user on first boot |

---

## Quick Start (Any Platform)

The fastest path on any Linux server with Docker installed:

```bash
# 1. Clone
git clone https://github.com/your-org/versenews.git
cd versenews

# 2. Configure
cp .env.example .env.prod
# Edit .env.prod — set SECRET_KEY, DB_PASSWORD, ALLOWED_HOSTS, SITE_DOMAIN

# 3. Start (HTTP only — add TLS after DNS is pointed)
docker compose -f docker-compose.prod.yml up -d

# 4. Verify
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs web --tail=50

# 5. Open browser
curl http://localhost/
```

---

## Platform: VPS / Ubuntu (DigitalOcean, AWS EC2, Hetzner)

### One-command provision

```bash
# On a fresh Ubuntu 22.04 / 24.04 droplet (as root):
export REPO_URL=https://github.com/your-org/versenews.git
export DOMAIN=versenews.com
curl -fsSL https://raw.githubusercontent.com/your-org/versenews/main/deploy/vps-setup.sh | bash
```

The script:
- Updates system packages
- Installs Docker + Compose plugin
- Creates a `versenews` deploy user
- Hardens SSH (disables password auth)
- Configures UFW firewall (ports 22, 80, 443)
- Enables Fail2ban
- Clones the repo
- Generates a random `.env.prod` stub
- Installs a systemd service that starts the stack on reboot

### Manual steps after provisioning

```bash
# Switch to deploy user
su - versenews
cd ~/versenews

# 1. Fill in real env values
nano .env.prod

# 2. Start the stack
docker compose -f docker-compose.prod.yml up -d

# 3. Issue TLS certificate (DNS must be pointed first)
export DOMAIN=versenews.com
export EMAIL=admin@versenews.com
chmod +x deploy/certbot-init.sh
./deploy/certbot-init.sh

# 4. Reload nginx with HTTPS config
docker compose -f docker-compose.prod.yml restart nginx
```

### DigitalOcean Droplet sizing

| Traffic | Droplet | Notes |
|---------|---------|-------|
| < 10k page views/day | Basic 2GB ($18/mo) | 2 gunicorn workers |
| 10k–100k/day | Basic 4GB ($36/mo) | 4 workers |
| 100k+/day | CPU-Optimized 8GB | Add Redis, scale workers |

### AWS EC2

Same process — use an `Ubuntu Server 22.04 LTS` AMI. Recommended:

- Instance: `t3.small` (staging) / `t3.medium` (production)
- Security group: ports 22, 80, 443
- Attach an EBS volume for persistent Docker volumes
- Use a Route 53 A record for your domain

```bash
# Connect and provision
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>
# Then run vps-setup.sh as above
```

---

## Platform: Railway

Railway builds from the `Dockerfile` automatically.

### Steps

1. **Create a new project** at [railway.app](https://railway.app)
2. **Add a PostgreSQL plugin** — Railway injects `DATABASE_URL`; map it:

```bash
# In Railway dashboard > Variables, add:
DJANGO_SETTINGS_MODULE=versenews.settings.production
SECRET_KEY=<generate one>
DEBUG=False
ALLOWED_HOSTS=your-app.up.railway.app
SITE_DOMAIN=your-app.up.railway.app
DB_HOST=${{Postgres.PGHOST}}
DB_PORT=${{Postgres.PGPORT}}
DB_NAME=${{Postgres.PGDATABASE}}
DB_USER=${{Postgres.PGUSER}}
DB_PASSWORD=${{Postgres.PGPASSWORD}}
EMAIL_HOST_USER=your@email.com
EMAIL_HOST_PASSWORD=app-password
```

3. **Connect your GitHub repo** — Railway deploys on every push to `main`
4. **Custom domain** — add it in the Railway Settings tab

The `deploy/railway.toml` is picked up automatically if placed at the repo root:

```bash
cp deploy/railway.toml railway.toml
git add railway.toml && git commit -m "chore: add railway config"
```

---

## Platform: Render

### Blueprint (one-click)

1. Fork or push this repo to GitHub
2. Go to [render.com/deploy](https://render.com/deploy)
3. Connect the repo — Render detects `deploy/render.yaml`
4. Update the `render.yaml` with your domain, then commit:

```bash
# Edit deploy/render.yaml:
#   - Replace "your-app.onrender.com" with your actual Render URL
#   - Optionally set a custom domain
cp deploy/render.yaml render.yaml
git add render.yaml && git commit -m "chore: add render blueprint"
```

5. Render automatically:
   - Provisions a managed PostgreSQL database
   - Builds the Docker image
   - Runs migrations via the entrypoint
   - Issues a TLS certificate

### Manual setup (no blueprint)

1. **New Web Service** → Docker → connect repo
2. **New PostgreSQL** → note the connection details
3. Set environment variables (same as Railway section above)
4. Set **Start Command**: `gunicorn versenews.wsgi:application -c gunicorn.conf.py`

---

## Platform: DigitalOcean App Platform

1. **Create App** → GitHub → select repo
2. Choose **Dockerfile** as the build method
3. **Add a Database** component → PostgreSQL 16
4. Set environment variables:

```
DJANGO_SETTINGS_MODULE=versenews.settings.production
SECRET_KEY=<generate>
DEBUG=False
ALLOWED_HOSTS=${APP_DOMAIN}
SITE_DOMAIN=${APP_DOMAIN}
DB_HOST=${db.HOSTNAME}
DB_PORT=${db.PORT}
DB_NAME=${db.DATABASE}
DB_USER=${db.USERNAME}
DB_PASSWORD=${db.PASSWORD}
```

5. Add a **Static Site** or use WhiteNoise (already configured) for static files
6. TLS is managed automatically by DO App Platform

> **Note on media files:** DigitalOcean App Platform containers are ephemeral.
> For persistent media uploads, attach a **Space** (S3-compatible) and configure
> `django-storages` + `boto3`. See the Scaling section.

---

## Platform: AWS (EC2 + ECR)

For teams wanting full AWS control with ECR image registry.

### Push image to ECR

```bash
# Authenticate
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  123456789.dkr.ecr.us-east-1.amazonaws.com

# Build & tag
docker build -t versenews --target runtime .
docker tag versenews:latest \
  123456789.dkr.ecr.us-east-1.amazonaws.com/versenews:latest

# Push
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/versenews:latest
```

### On EC2

```bash
# Pull from ECR
aws ecr get-login-password ... | docker login ...
docker pull 123456789.dkr.ecr.us-east-1.amazonaws.com/versenews:latest

# Update docker-compose.prod.yml image line:
# image: 123456789.dkr.ecr.us-east-1.amazonaws.com/versenews:latest

docker compose -f docker-compose.prod.yml up -d
```

### GitHub Actions with ECR

Add these secrets to your GitHub repo:

| Secret | Value |
|--------|-------|
| `AWS_ACCESS_KEY_ID` | IAM user key |
| `AWS_SECRET_ACCESS_KEY` | IAM user secret |
| `AWS_REGION` | e.g. `us-east-1` |
| `ECR_REGISTRY` | `123456789.dkr.ecr.us-east-1.amazonaws.com` |

Then update `.github/workflows/ci.yml` build step to push to ECR instead of GHCR.

---

## TLS / SSL Certificate

### Automatic (Let's Encrypt via Certbot)

DNS must be pointed at your server before running this.

```bash
# Set your domain and email
export DOMAIN=versenews.com
export EMAIL=admin@versenews.com

# Issue certificate
chmod +x deploy/certbot-init.sh
./deploy/certbot-init.sh
```

Auto-renewal runs as a background certbot service in `docker-compose.prod.yml`.
Certificates renew every 12 hours if within 30 days of expiry.

### Manual check / force renewal

```bash
docker compose -f docker-compose.prod.yml run --rm certbot renew --dry-run
docker compose -f docker-compose.prod.yml run --rm certbot renew --force-renewal
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload
```

### After getting the certificate

Update `nginx/nginx.prod.conf` — replace `versenews.com` with your actual domain:

```bash
sed -i 's/versenews\.com/yourdomain.com/g' nginx/nginx.prod.conf
docker compose -f docker-compose.prod.yml restart nginx
```

---

## CI/CD with GitHub Actions

Two workflow files are included:

| File | Trigger | What it does |
|------|---------|--------------|
| `.github/workflows/ci.yml` | Push to `main`/`develop`, PRs | Lint → Test (matrix) → Build & push Docker image to GHCR |
| `.github/workflows/deploy.yml` | After CI passes on `main`, or manual | SSH into server, pull image, rolling restart |

### Required GitHub Secrets

Go to **Settings → Secrets and variables → Actions** and add:

| Secret | Description |
|--------|-------------|
| `DEPLOY_HOST` | Server IP or hostname |
| `DEPLOY_USER` | SSH username (e.g. `versenews`) |
| `DEPLOY_SSH_KEY` | Private SSH key (content of `~/.ssh/id_ed25519`) |
| `DEPLOY_PORT` | SSH port (default `22`) |
| `DEPLOY_PATH` | Absolute path on server e.g. `/home/versenews/versenews` |

### Generating a deploy SSH key

```bash
# On your local machine
ssh-keygen -t ed25519 -C "github-actions-deploy" -f ~/.ssh/versenews_deploy

# Copy public key to server
ssh-copy-id -i ~/.ssh/versenews_deploy.pub versenews@YOUR_SERVER_IP

# Add private key content to GitHub secret DEPLOY_SSH_KEY
cat ~/.ssh/versenews_deploy
```

### Branch strategy

```
main      → production deploy (auto via CI/CD)
develop   → CI only (no deploy)
feature/* → CI only on PR
```

---

## Database Backups

### Manual backup

```bash
# Dump to timestamped file
docker compose -f docker-compose.prod.yml exec db \
  pg_dump -U versenews_user versenews_db \
  | gzip > "backup_$(date +%Y%m%d_%H%M%S).sql.gz"
```

### Automated daily backup (cron on host)

```bash
# Add to root's crontab:  crontab -e
0 2 * * * cd /home/versenews/versenews && \
  docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump -U versenews_user versenews_db | gzip \
  > /var/backups/versenews/db_$(date +\%Y\%m\%d).sql.gz \
  && find /var/backups/versenews -name "*.sql.gz" -mtime +30 -delete
```

### Restore from backup

```bash
gunzip -c backup_20240101_020000.sql.gz | \
  docker compose -f docker-compose.prod.yml exec -T db \
  psql -U versenews_user versenews_db
```

---

## Monitoring & Logs

### View logs

```bash
# All services
docker compose -f docker-compose.prod.yml logs -f

# Web only (gunicorn + Django)
docker compose -f docker-compose.prod.yml logs -f web

# Nginx access + error
docker compose -f docker-compose.prod.yml logs -f nginx

# Last 100 lines
docker compose -f docker-compose.prod.yml logs --tail=100 web
```

### Health check

```bash
# Container status
docker compose -f docker-compose.prod.yml ps

# Django system check (inside container)
docker compose -f docker-compose.prod.yml exec web \
  python manage.py check --deploy
```

### Resource usage

```bash
docker stats --no-stream
```

---

## Scaling

### More Gunicorn workers

Increase via env var — no code change needed:

```bash
# In .env.prod
GUNICORN_WORKERS=9

docker compose -f docker-compose.prod.yml up -d web
```

Rule of thumb: `(CPU cores × 2) + 1`. A 4-core server → 9 workers.

### Redis caching

Add Redis to `docker-compose.prod.yml` and set `REDIS_URL`:

```yaml
# In docker-compose.prod.yml services:
  redis:
    image: redis:7-alpine
    restart: always
    networks: [backend]
    deploy:
      resources:
        limits:
          memory: 128M
```

```bash
# In .env.prod
REDIS_URL=redis://redis:6379/0
```

The production settings automatically use Redis when `REDIS_URL` is set.

### Persistent media on S3 (recommended for multi-instance)

```bash
pip install django-storages boto3
```

Add to `versenews/settings/production.py`:

```python
# S3 media storage
if config('AWS_STORAGE_BUCKET_NAME', default=''):
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    AWS_STORAGE_BUCKET_NAME = config('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME      = config('AWS_S3_REGION_NAME', default='us-east-1')
    AWS_S3_CUSTOM_DOMAIN    = f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com"
    MEDIA_URL               = f"https://{AWS_S3_CUSTOM_DOMAIN}/"
```

---

## Troubleshooting

### Container won't start

```bash
# Check logs for the failing service
docker compose -f docker-compose.prod.yml logs web
docker compose -f docker-compose.prod.yml logs db
```

### `DisallowedHost` error

Your `ALLOWED_HOSTS` doesn't include the request host. Update `.env.prod`:

```
ALLOWED_HOSTS=versenews.com,www.versenews.com,your-server-ip
```

### Static files returning 404

```bash
# Re-run collectstatic inside the container
docker compose -f docker-compose.prod.yml exec web \
  python manage.py collectstatic --noinput --clear
```

### Database connection refused

```bash
# Check postgres is healthy
docker compose -f docker-compose.prod.yml ps db

# Verify env vars match between web and db services
docker compose -f docker-compose.prod.yml exec web env | grep DB_
```

### Permission denied on media uploads

```bash
docker compose -f docker-compose.prod.yml exec web \
  chown -R appuser:appgroup /app/media
```

### Certbot: `No valid A record found`

DNS hasn't propagated yet. Check with:

```bash
dig +short A versenews.com
nslookup versenews.com 8.8.8.8
```

Wait for propagation (up to 24–48 h for new domains) then re-run `certbot-init.sh`.

### Out of memory (workers killed)

Reduce worker count or upgrade server:

```bash
# .env.prod
GUNICORN_WORKERS=2
```

---

## Quick Reference

```bash
# Start production stack
docker compose -f docker-compose.prod.yml up -d

# Stop
docker compose -f docker-compose.prod.yml down

# Restart a single service
docker compose -f docker-compose.prod.yml restart web

# Deploy new image (after CI push)
docker compose -f docker-compose.prod.yml pull web
docker compose -f docker-compose.prod.yml up -d web

# Open Django shell
docker compose -f docker-compose.prod.yml exec web python manage.py shell

# Create superuser manually
docker compose -f docker-compose.prod.yml exec web \
  python manage.py createsuperuser

# Run migrations manually
docker compose -f docker-compose.prod.yml exec web \
  python manage.py migrate

# Full stack rebuild (after code change)
docker compose -f docker-compose.prod.yml build --no-cache web
docker compose -f docker-compose.prod.yml up -d
```
