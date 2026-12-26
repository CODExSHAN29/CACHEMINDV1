#!/bin/sh
set -eu

# Render Free does not provide a separate pre-deploy job.
alembic upgrade head
exec uvicorn backend.app.main:app --host 0.0.0.0 --port "${PORT:-10000}" --workers 1 --no-access-log
