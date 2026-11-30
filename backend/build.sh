#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput

# Demo accounts for first deploy / redeploy. Safe to re-run (update_or_create).
if [ "${SEED_DEMO:-1}" = "1" ]; then
  python manage.py seed_demo
fi
