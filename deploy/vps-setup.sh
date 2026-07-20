#!/bin/bash
# deploy/vps-setup.sh
# ──────────────────────────────────────────────────────────────────
# One-shot provisioning script for a fresh Ubuntu 22.04 / 24.04 VPS
# Supports: DigitalOcean Droplets, AWS EC2, Hetzner, Linode, etc.
#
# Usage (as root):
#   curl -fsSL https://raw.githubusercontent.com/your-org/versenews/main/deploy/vps-setup.sh | bash
#
# Or clone the repo first and run:
#   chmod +x deploy/vps-setup.sh && sudo ./deploy/vps-setup.sh
# ──────────────────────────────────────────────────────────────────
set -euo pipefail

DEPLOY_USER="${DEPLOY_USER:-versenews}"
APP_DIR="/home/${DEPLOY_USER}/versenews"
REPO_URL="${REPO_URL:-https://github.com/your-org/versenews.git}"
DOMAIN="${DOMAIN:-versenews.com}"

echo "════════════════════════════════════════"
echo "  Verse News – VPS Provisioning Script"
echo "  Ubuntu 22.04 / 24.04"
echo "════════════════════════════════════════"

# ── 1. System updates ────────────────────────────────────────────
apt-get update -qq
apt-get upgrade -y -qq
apt-get install -y --no-install-recommends \
  curl wget git ufw fail2ban \
  apt-transport-https ca-certificates gnupg lsb-release

# ── 2. Docker ────────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
  echo "[setup] Installing Docker..."
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) \
    signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] \
    https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -qq
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
  systemctl enable docker
  systemctl start docker
  echo "[setup] Docker installed."
fi

# ── 3. Create deploy user ────────────────────────────────────────
if ! id -u "${DEPLOY_USER}" &>/dev/null; then
  echo "[setup] Creating user: ${DEPLOY_USER}"
  useradd -m -s /bin/bash "${DEPLOY_USER}"
  usermod -aG docker "${DEPLOY_USER}"
fi

# ── 4. SSH hardening ────────────────────────────────────────────
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
sed -i 's/PasswordAuthentication yes/PasswordAuthentication no/'  /etc/ssh/sshd_config
systemctl reload sshd

# ── 5. Firewall ─────────────────────────────────────────────────
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
echo "[setup] Firewall configured."

# ── 6. Fail2ban ─────────────────────────────────────────────────
systemctl enable fail2ban
systemctl start fail2ban

# ── 7. Clone / pull repository ───────────────────────────────────
if [ -d "${APP_DIR}/.git" ]; then
  echo "[setup] Updating existing repo..."
  su -c "git -C ${APP_DIR} pull origin main" "${DEPLOY_USER}"
else
  echo "[setup] Cloning repository..."
  su -c "git clone ${REPO_URL} ${APP_DIR}" "${DEPLOY_USER}"
fi

# ── 8. Environment file ──────────────────────────────────────────
if [ ! -f "${APP_DIR}/.env.prod" ]; then
  echo "[setup] Creating .env.prod from example..."
  cp "${APP_DIR}/.env.example" "${APP_DIR}/.env.prod"
  # Generate a random secret key
  SECRET=$(python3 -c "import secrets,string; print(''.join(secrets.choice(string.ascii_letters+string.digits+'!@#\$%^&*(-_=+)') for _ in range(50)))")
  sed -i "s/your-50-char-secret-key-here/${SECRET}/" "${APP_DIR}/.env.prod"
  chown "${DEPLOY_USER}:${DEPLOY_USER}" "${APP_DIR}/.env.prod"
  chmod 600 "${APP_DIR}/.env.prod"
  echo ""
  echo "⚠️  IMPORTANT: Edit ${APP_DIR}/.env.prod and set:"
  echo "     DB_PASSWORD, ALLOWED_HOSTS, SITE_DOMAIN, EMAIL_*"
  echo ""
fi

# ── 9. Systemd service (optional – restarts on reboot) ──────────
cat > /etc/systemd/system/versenews.service << EOF
[Unit]
Description=Verse News Docker Compose
Requires=docker.service
After=docker.service network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
User=${DEPLOY_USER}
WorkingDirectory=${APP_DIR}
ExecStart=/usr/bin/docker compose -f docker-compose.prod.yml up -d
ExecStop=/usr/bin/docker compose -f docker-compose.prod.yml down
TimeoutStartSec=300

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable versenews.service

echo ""
echo "════════════════════════════════════════"
echo "  Provisioning complete!"
echo ""
echo "  Next steps:"
echo "  1. Edit  ${APP_DIR}/.env.prod"
echo "  2. Run   cd ${APP_DIR} && docker compose -f docker-compose.prod.yml up -d"
echo "  3. Issue SSL cert (see DEPLOYMENT.md)"
echo "════════════════════════════════════════"
