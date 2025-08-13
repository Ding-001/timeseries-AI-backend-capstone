# Superset Docker Setup

## Prerequisites

- [Docker](https://www.docker.com/get-started)
- [Docker Compose](https://docs.docker.com/compose/install/)

## Quick Start

```bash
docker compose up
```

Access: http://localhost:8088

## Configuration

Configuration is mounted from `./docker/pythonpath_dev/superset_config.py`.

### Local Overrides

Copy `superset_config_local.example` to `superset_config_docker.py` for local settings.

### Additional Packages

1. Create `./docker/requirements-local.txt`
2. Add packages
3. Rebuild: `docker compose down -v && docker compose up`

## Development

- Hot reload enabled for Python and JavaScript changes
- Database auto-initializes on first startup
- Reload browser for frontend changes

## Production

Use `docker-compose-non-dev.yml` for production deployment.

## Troubleshooting

**macOS Memory Issues**: Increase Docker memory allocation if build exits with code 137.
