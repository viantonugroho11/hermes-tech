# VPS Deployment Guide

Deploy the Hermes Engineering Platform on a Virtual Private Server (VPS).

## Prerequisites

- VPS with Ubuntu 22.04+ (recommended: 2+ CPU, 4GB+ RAM)
- Domain name (optional, for webhooks)
- Telegram Bot Token (from BotFather)
- API keys (OpenRouter, Anthropic, etc.)
- Docker and Docker Compose installed on the VPS

## Quick Start

### 1. Provision VPS

```bash
# SSH into your VPS
ssh user@your-vps-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo apt install -y docker-compose-plugin
```

### 2. Clone Repository

```bash
git clone <your-repo-url> /opt/hermes-engineering
cd /opt/hermes-engineering
```

### 3. Configure Environment

```bash
cp docker/.env.example docker/.env
nano docker/.env

# Fill in your credentials:
# - TELEGRAM_BOT_TOKEN
# - TELEGRAM_ALLOWED_USERS
# - OPENROUTER_API_KEY
# - ANTHROPIC_API_KEY
```

### 4. Create Profile Configs

```bash
# Create configuration for each engineering profile
for profile in architect frontend backend devops qa researcher documenter reviewer; do
    mkdir -p hermes-profiles/$profile
    cp configs/config.yaml hermes-profiles/$profile/config.yaml
    # Edit model and provider for each profile as needed
done
```

### 5. Start Gateway

```bash
cd docker

# Start the main gateway
docker compose up -d hermes-gateway

# View logs
docker compose logs -f hermes-gateway
```

### 6. Start Engineering Profiles (Optional)

To run all profiles as separate Telegram bots (requires unique bot tokens):

```bash
# Edit .env to add different bot tokens for each profile
docker compose --profile engineering up -d
```

## Single-Bot Setup (Recommended)

For a single Telegram bot that routes based on mentions:

### Configure gateway routing

Edit `~/.hermes/config.yaml` on the host:

```yaml
telegram:
  require_mention: true
  exclusive_bot_mentions: true
```

The Hermes planner analyzes messages and delegates to the appropriate profile via `delegate_task`.

## Systemd Service

Create a systemd service for auto-start:

```bash
sudo nano /etc/systemd/system/hermes-engineering.service
```

```ini
[Unit]
Description=Hermes Engineering Platform
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/hermes-engineering/docker
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
StandardOutput=journal

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable hermes-engineering
sudo systemctl start hermes-engineering
```

## Webhook Mode (Optional)

For serverless-friendly deployments using Telegram webhooks:

```bash
# Edit docker/.env
TELEGRAM_WEBHOOK_URL=https://your-domain.com/telegram
TELEGRAM_WEBHOOK_SECRET=$(openssl rand -hex 32)
```

Ensure port 8443 is exposed and your domain has a valid SSL certificate.

## Monitoring

```bash
# Check gateway logs
docker compose logs -f hermes-gateway

# Check profile logs
docker compose logs -f hermes-backend

# Restart a profile
docker compose restart hermes-backend

# Status of all services
docker compose ps
```

## Backup

```bash
# Backup Hermes state
tar -czf hermes-backup-$(date +%Y%m%d).tar.gz \
    /opt/hermes-engineering/hermes-profiles \
    /opt/hermes-engineering/skills

# Restore
tar -xzf hermes-backup-*.tar.gz -C /opt/hermes-engineering/
```

## Scaling

For production workloads:

- Use a dedicated VPS for each profile (recommended)
- Use Kubernetes for container orchestration
- Set up database (PostgreSQL) for persistent state
- Use Redis for caching and pub/sub
- Configure Prometheus + Grafana for monitoring
- Set up log aggregation with Loki

## Security

- Use a firewall (ufw): `sudo ufw enable && sudo ufw allow 22,8443/tcp`
- Use fail2ban for SSH protection
- Keep Docker and system updated
- Rotate API keys regularly
- Use secrets management for production (Vault, AWS Secrets Manager)
- Run each profile with minimal IAM permissions
