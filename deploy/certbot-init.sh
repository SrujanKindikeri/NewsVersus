#!/bin/bash
# deploy/certbot-init.sh
# ──────────────────────────────────────────────────────────────────
# Issue an initial Let's Encrypt TLS certificate using certbot webroot.
# Run ONCE after the site is live on HTTP (80) but before enabling HTTPS.
#
# Prerequisites:
#   - Docker Compose stack is up (nginx serving HTTP, certbot service running)
#   - Your domain DNS is pointed at this server
#   - Port 80 is publicly accessible
#
# Usage:
#   export DOMAIN=versenews.com EMAIL=admin@versenews.com
#   chmod +x deploy/certbot-init.sh && ./deploy/certbot-init.sh
# ──────────────────────────────────────────────────────────────────
set -euo pipefail

DOMAIN="${DOMAIN:?Set DOMAIN env var, e.g. versenews.com}"
EMAIL="${EMAIL:?Set EMAIL env var for Let's Encrypt notices}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"

echo "[certbot] Requesting certificate for ${DOMAIN} and www.${DOMAIN}..."

docker compose -f "${COMPOSE_FILE}" run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  --email "${EMAIL}" \
  --agree-tos \
  --no-eff-email \
  --force-renewal \
  -d "${DOMAIN}" \
  -d "www.${DOMAIN}"

echo "[certbot] Certificate issued. Reloading nginx..."
docker compose -f "${COMPOSE_FILE}" exec nginx nginx -s reload

echo ""
echo "✅  TLS certificate issued for ${DOMAIN}"
echo "    Auto-renewal is handled by the certbot service in docker-compose.prod.yml"
echo ""
echo "    Next: update nginx/nginx.prod.conf server_name lines if needed, then:"
echo "    docker compose -f ${COMPOSE_FILE} restart nginx"
