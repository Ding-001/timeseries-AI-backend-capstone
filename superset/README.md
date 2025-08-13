# Apache Superset

Persistent storage configuration for team collaboration.

## Quick Start

```bash
docker-compose up superset
```

Access: http://localhost:8088 (admin/admin)

## Structure

```
superset/
├── data/               # Persistent storage
├── superset_config.py  # Configuration
└── README.md
```

## Notes

- Data persisted in `superset/data/` directory
- Dashboards shared via git
- Database initialization on first startup