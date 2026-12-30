#!/usr/bin/env sh
set -e

# Apply DB migrations (idempotent).
echo "Running database migrations..."
alembic upgrade head || echo "alembic upgrade skipped/failed (continuing)"

# Seed demo data and train a model on first boot if no artifact exists.
if [ ! -f "${FRESHCAST_MODEL_DIR:-./artifacts}/${FRESHCAST_MODEL_NAME:-forecaster}.pkl" ]; then
  echo "No model artifact found — seeding demo data and training..."
  python scripts/seed_db.py --stores 3 --days 540
  python scripts/train.py --from-db --holdout-days 60
fi

echo "Starting: $*"
exec "$@"
