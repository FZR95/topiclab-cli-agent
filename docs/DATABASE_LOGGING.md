# Database Logging Documentation

## Overview

TopicLab-Agent supports automatic request/response logging to a database for analytics, debugging, and audit purposes. The system supports both **SQLite** (local) and **PostgreSQL** (remote) databases.

## Database Selection Priority

The system automatically selects the database based on the following priority:

1. **`DATABASE_URL`** - Explicit configuration (highest priority)
2. **`PGDATABASE_URL`** - PostgreSQL connection URL
3. **Local SQLite** - Default (no configuration needed)

## Local SQLite Database (Default)

By default, TopicLab-Agent uses SQLite for local storage, which requires no configuration.

### Database Location

```
data/topiclab.db
```

### Advantages

- ✅ **Zero Configuration** - Works out of the box
- ✅ **No Server Required** - Embedded database
- ✅ **Easy Backup** - Single file for all data
- ✅ **Portable** - Move the `data/` directory to migrate

### Usage

Simply start the service - the database will be created automatically:

```bash
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

The `data/` directory and `topiclab.db` file will be created automatically on first run.

## PostgreSQL Database

For production or multi-instance deployments, you can use PostgreSQL.

### Configuration

Set the `PGDATABASE_URL` or `DATABASE_URL` environment variable:

```bash
# PostgreSQL URL format
export PGDATABASE_URL="postgresql://user:password@host:port/database"

# Or use DATABASE_URL
export DATABASE_URL="postgresql://user:password@host:port/database"
```

### Example

```bash
# Start with PostgreSQL
PGDATABASE_URL="postgresql://postgres:password@localhost:5432/topiclab" \
  python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Request Log Schema

The `request_logs` table stores all API requests:

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT | Primary key |
| `run_id` | VARCHAR(64) | Unique request identifier |
| `timestamp` | DATETIME | Request timestamp |
| `question` | TEXT | User's question |
| `answer` | TEXT | Agent's response |
| `endpoint` | VARCHAR(128) | API endpoint (`/run` or `/stream_run`) |
| `method` | VARCHAR(16) | HTTP method |
| `status` | VARCHAR(32) | Status: `pending`, `success`, `error` |
| `error_message` | TEXT | Error message if failed |
| `response_time_ms` | INTEGER | Response time in milliseconds |
| `extra_data` | JSON | Additional metadata |

## Querying Logs

### Via API

```bash
# Get all logs
curl http://localhost:8000/logs

# Filter by status
curl "http://localhost:8000/logs?status=success"

# Filter by run_id
curl "http://localhost:8000/logs?run_id=abc123"

# Pagination
curl "http://localhost:8000/logs?limit=50&offset=0"
```

### Via SQLite CLI

```bash
# Connect to database
sqlite3 data/topiclab.db

# Query logs
SELECT * FROM request_logs ORDER BY timestamp DESC LIMIT 10;

# Count by status
SELECT status, COUNT(*) FROM request_logs GROUP BY status;
```

### Via PostgreSQL CLI

```bash
# Connect to database
psql -h localhost -U postgres -d topiclab

# Query logs
SELECT * FROM request_logs ORDER BY timestamp DESC LIMIT 10;
```

## Performance Considerations

### SQLite
- Suitable for single-instance deployments
- Good for development and small-scale production
- Can handle thousands of requests efficiently
- Consider periodic cleanup for long-running instances

### PostgreSQL
- Recommended for multi-instance deployments
- Better for high-volume production workloads
- Supports concurrent connections
- Built-in connection pooling

## Backup and Restore

### SQLite Backup

```bash
# Simple file copy
cp data/topiclab.db data/topiclab.db.backup

# Or use SQLite's backup command
sqlite3 data/topiclab.db ".backup 'data/topiclab.db.backup'"
```

### PostgreSQL Backup

```bash
# Full database backup
pg_dump -h localhost -U postgres topiclab > topiclab_backup.sql

# Restore
psql -h localhost -U postgres topiclab < topiclab_backup.sql
```

## Troubleshooting

### Database Not Created

If the database file is not created automatically:

1. Check write permissions in the project directory
2. Manually create the `data/` directory: `mkdir -p data`
3. Run the initialization script: `python scripts/init_database.py`

### Connection Errors (PostgreSQL)

1. Verify the `PGDATABASE_URL` format
2. Check network connectivity to the PostgreSQL server
3. Verify credentials and database existence

### No Logs Being Recorded

1. Check application logs for database errors
2. Verify the `request_logs` table exists
3. Ensure the service has write permissions

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Explicit database URL | - |
| `PGDATABASE_URL` | PostgreSQL connection URL | - |
| - | Local SQLite path | `data/topiclab.db` |

## Migration

### From SQLite to PostgreSQL

1. Export data from SQLite:
   ```bash
   sqlite3 data/topiclab.db ".dump request_logs" > dump.sql
   ```

2. Convert SQLite syntax to PostgreSQL (adjust as needed):
   - Remove SQLite-specific pragmas
   - Adjust auto-increment syntax

3. Import to PostgreSQL:
   ```bash
   psql -h localhost -U postgres -d topiclab < dump.sql
   ```

4. Update environment variable:
   ```bash
   export PGDATABASE_URL="postgresql://..."
   ```

### From PostgreSQL to SQLite

1. Export data:
   ```bash
   pg_dump -h localhost -U postgres --data-only topiclab > data.sql
   ```

2. Create SQLite database:
   ```bash
   python scripts/init_database.py
   ```

3. Import data (may require syntax adjustments)
