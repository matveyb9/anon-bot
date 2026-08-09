#!/bin/sh
# Apply migrations, then hand over to the bot process (PID 1 stays signal-correct).
set -eu
echo "running database migrations..."
alembic upgrade head
exec "$@"
