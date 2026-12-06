#!/usr/bin/env bash
# Ship the latest main to the Droplet.
#
#   deploy/deploy.sh deploy@<droplet-ip>
#
# Push your commits to GitHub first: the server pulls from there.
# Optional environment variables:
#   APP_DIR   where the repo lives on the server (default: ireally, in the home directory)
#   SITE_URL  the address to health-check afterwards (default: https://ireally.dev)
set -euo pipefail

HOST="${1:?usage: deploy/deploy.sh <ssh-host>, for example deploy@203.0.113.10}"
APP_DIR="${APP_DIR:-ireally}"
SITE_URL="${SITE_URL:-https://ireally.dev}"
COMPOSE="docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env.prod"

echo "==> Deploying to $HOST"
# Everything between the quotes runs on the server. `set -e` stops at the
# first failing step, so a failed build never restarts the running site.
ssh "$HOST" "
  set -euo pipefail
  cd '$APP_DIR'
  echo '--> Pulling latest main'
  git pull --ff-only origin main
  echo '--> Building images'
  $COMPOSE build
  echo '--> Restarting (the API applies migrations before it starts serving)'
  $COMPOSE up -d --wait --remove-orphans
  docker image prune -f >/dev/null
  echo \"--> Now running: \$(git log -1 --format='%h %s')\"
"

echo "==> Checking $SITE_URL/api/v1/health"
for attempt in 1 2 3 4 5 6; do
  if body="$(curl -fsS --max-time 10 "$SITE_URL/api/v1/health")" \
    && [[ "$body" == *'"status":"ok"'* && "$body" == *'"db":true'* ]]; then
    echo "==> Deployed and healthy: $body"
    exit 0
  fi
  sleep 5
done

echo "!!! DEPLOY FAILED: $SITE_URL/api/v1/health did not report ok." >&2
echo "!!! Look at the logs: ssh $HOST 'cd $APP_DIR && $COMPOSE logs --tail 100'" >&2
exit 1
