# Superset Docker Deployment Guide

## Overview

Deployment guide for Apache Superset with Docker, including common issues and solutions.

## Deployment Info

- Superset: 3.1.0
- Database: PostgreSQL 13-alpine
- URL: http://localhost:8088
- Username: admin
- Password: admin

## Common Issues

### Threading Issues

**Problem**: RuntimeError: can't start new thread

**Solution**: Use privileged mode to allow container thread creation.

```yaml
superset:
  image: apache/superset:3.1.0
  privileged: true
  environment:
    - OPENBLAS_NUM_THREADS=1
    - OMP_NUM_THREADS=1
    - MALLOC_ARENA_MAX=1
  ulimits:
    nproc: 65535
    nofile:
      soft: 65535
      hard: 65535
```

### Memory Issues

**Problem**: PostgreSQL memory allocation failures

**Solution**: Use PostgreSQL 13-alpine instead of newer versions.

## Deployment Steps

### Prerequisites

- Docker 19.03+
- Docker Compose 1.29+

### Start Services

```bash
# Start database
docker-compose up -d db

# Wait for database initialization
sleep 15

# Start Superset
docker-compose up -d superset

# Check status
docker-compose ps
```

### Verify Deployment

```bash
# Check logs
docker logs superset_app --tail=20

# Test HTTP response
curl -I http://localhost:8088/login/
```

### Access Superset

Open http://localhost:8088 and login with admin/admin.

## Operations

### Stop/Restart

```bash
# Stop
docker-compose stop superset

# Restart
docker-compose up -d superset

# View logs
docker-compose logs -f superset
```

## Troubleshooting

### Container Won't Start

```bash
# Check port usage
netstat -tlnp | grep :8088

# Test threading
docker run --rm --privileged python:3.9-slim python -c "
import threading
t = threading.Thread(target=lambda: print('OK'))
t.start()
t.join()
"
```

### Database Issues

```bash
# Check PostgreSQL
docker-compose ps db
docker logs <db_container_name>
```

### Access Issues

```bash
# Check firewall
sudo ufw status

# Check health
curl -f http://localhost:8088/health
```

## Security Notes

- Privileged mode is acceptable for development
- Change default password in production
- Restrict network access in production

## System Requirements

- Ubuntu 20.04+
- 4GB RAM minimum
- 10GB disk space
- Port 8088 available

## Maintenance

### Update Version

```bash
docker-compose down
docker-compose pull superset
docker-compose up -d superset
```

### Backup Data

```bash
docker exec -t <db_container> pg_dumpall -c -U postgres > backup.sql
```