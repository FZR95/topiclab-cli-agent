# Database Logging Feature

This document describes the database logging functionality for TopicLab-Agent.

## Overview

TopicLab-Agent automatically logs all API requests and responses to a PostgreSQL database for analytics, debugging, and auditing purposes.

## Database Schema

### Table: `request_logs`

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT | Primary key, auto-increment |
| `run_id` | VARCHAR(64) | Unique request identifier |
| `timestamp` | TIMESTAMP | Request timestamp (UTC) |
| `question` | TEXT | User's question |
| `answer` | TEXT | Agent's response |
| `endpoint` | VARCHAR(128) | API endpoint called |
| `method` | VARCHAR(16) | HTTP method (POST/GET) |
| `status` | VARCHAR(32) | Request status (pending/success/error) |
| `error_message` | TEXT | Error message if failed |
| `response_time_ms` | INTEGER | Response time in milliseconds |
| `metadata` | JSON | Additional metadata |

### Indexes

- `idx_request_logs_run_id` - For filtering by run_id
- `idx_request_logs_timestamp` - For time-based queries
- `idx_request_logs_status` - For filtering by status

## API Endpoints

### Retrieve Logs

**Endpoint**: `GET /logs`

**Query Parameters**:
- `limit`: Maximum number of logs to retrieve (default: 100, max: 1000)
- `offset`: Offset for pagination (default: 0)
- `status`: Filter by status (pending/success/error)
- `run_id`: Filter by run_id

**Example**:
```bash
# Get latest 10 logs
curl http://localhost:8000/logs?limit=10

# Get error logs
curl http://localhost:8000/logs?status=error

# Get specific request
curl http://localhost:8000/logs?run_id=abc123
```

**Response**:
```json
{
  "total": 1,
  "limit": 100,
  "offset": 0,
  "logs": [
    {
      "id": 1,
      "run_id": "abc123",
      "timestamp": "2026-01-01T12:00:00Z",
      "question": "How to initialize topiclab-cli?",
      "answer": "topiclab session ensure --base-url ...",
      "endpoint": "/run",
      "method": "POST",
      "status": "success",
      "error_message": null,
      "response_time_ms": 1500,
      "metadata": null
    }
  ]
}
```

## Setup

### 1. Database Configuration

Ensure `PGDATABASE_URL` environment variable is set:

```bash
export PGDATABASE_URL="postgresql://user:password@localhost:5432/database"
```

### 2. Initialize Database

Run the initialization script to create tables:

```bash
python scripts/init_database.py
```

Or simply start the service - tables will be created automatically on startup.

### 3. Verify

Check logs are being recorded:

```bash
# Make a request
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"type": "human", "content": "test"}]}'

# Check logs
curl http://localhost:8000/logs?limit=1
```

## Features

- ✅ Automatic logging of all requests
- ✅ Response time tracking
- ✅ Error logging with details
- ✅ Pagination support
- ✅ Filtering by status and run_id
- ✅ Auto-recovery from database errors
- ✅ Non-blocking (doesn't affect API performance)

## Monitoring

### Check Database Connection

```bash
# Via API (implicit)
curl http://localhost:8000/logs?limit=1

# Via script
python scripts/init_database.py
```

### Query Logs Directly

```sql
-- Latest 10 logs
SELECT * FROM request_logs ORDER BY timestamp DESC LIMIT 10;

-- Error logs
SELECT * FROM request_logs WHERE status = 'error' ORDER BY timestamp DESC;

-- Average response time
SELECT AVG(response_time_ms) FROM request_logs WHERE status = 'success';

-- Logs per day
SELECT DATE(timestamp), COUNT(*) FROM request_logs GROUP BY DATE(timestamp);
```

## Troubleshooting

### Database Connection Failed

If database connection fails, the API will continue to work but logging will be disabled.

Check logs:
```bash
tail -f /app/work/logs/bypass/app.log | grep "Database"
```

Common issues:
1. `PGDATABASE_URL` not set
2. Database server not running
3. Firewall blocking connection
4. Invalid credentials

### Logs Not Being Saved

1. Check database connection
2. Check application logs for errors
3. Verify table exists: `\dt request_logs` in psql
4. Check permissions

## Performance

- Database writes are asynchronous and non-blocking
- Average overhead: < 5ms per request
- Connection pooling enabled (100 connections)
- Automatic reconnection on failure
