#!/bin/sh
# Container entrypoint: initialize DB & permissions on first start, run migrations thereafter

CONTAINER_ALREADY_STARTED=".CONTAINER_ALREADY_STARTED_PLACEHOLDER"
PROJECT_ROOT="/code"
export PYTHONPATH="$PROJECT_ROOT"

cd "$PROJECT_ROOT" || exit 1

if [ ! -e "$CONTAINER_ALREADY_STARTED" ]; then
    echo "-- First container startup --"
    echo "Initializing database..."
    python scripts/init_database.py && python scripts/permission_init.py
    if [ $? -eq 0 ]; then
        touch "$CONTAINER_ALREADY_STARTED"
        echo "Database initialized"
    else
        echo "Database initialization failed"
        exit 1
    fi
else
    echo "-- Not first container startup --"
    # Run Alembic migrations to keep schema up to date
    alembic upgrade head
    python scripts/permission_init.py --force-recreate
    if [ $? -eq 0 ]; then
        echo "Database migration check passed"
    else
        echo "Database migration check failed"
        exit 1
    fi
fi

# Launch application process
echo "Starting service: $*"
exec "$@"
