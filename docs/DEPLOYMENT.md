# CloudVault Deployment Guide

## 1. Docker Compose Deployment (Recommended)

CloudVault ships with a multi-container `docker-compose.yml` running:
- `db`: PostgreSQL 16
- `redis`: Redis 7 (for Celery background tasks)
- `web`: Django + Gunicorn WSGI server
- `nginx`: Reverse proxy with 512 MB upload limit and static asset caching

### Steps
1. Copy `.env.example` to `.env` and set a strong `CLOUDVAULT_SECRET_KEY` and `POSTGRES_PASSWORD`.
2. Build and start the stack:
   ```bash
   docker compose up -d --build
   ```
3. Create an administrator account:
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```
4. Verify health:
   ```bash
   curl http://localhost/health/
   ```

## 2. Production Security Checklist
- Set `CLOUDVAULT_DEBUG=False`.
- Set `CLOUDVAULT_ALLOWED_HOSTS` to your domain(s).
- Terminate TLS/HTTPS at Nginx or your load balancer.
- Mount `media_storage` and `backups_storage` on persistent, backed-up volumes.
