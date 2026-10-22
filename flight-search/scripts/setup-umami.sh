#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

UMAMI_URL="${UMAMI_URL:-http://localhost:3000}"
UMAMI_USER="${UMAMI_USER:-admin}"
UMAMI_PASSWORD="${UMAMI_PASSWORD:-umami}"
WEBSITE_NAME="${WEBSITE_NAME:-euroweekender.com}"
WEBSITE_DOMAIN="${WEBSITE_DOMAIN:-localhost}"
SITE_DOMAIN="${SITE_DOMAIN:-euroweekender.com}"

# Root .env is used by docker compose frontend builds (production).
# frontend/.env is used by local Vite and may proxy via /umami.
PROD_SCRIPT_URL="${PROD_SCRIPT_URL:-https://analytics.${SITE_DOMAIN}/script.js}"
LOCAL_SCRIPT_URL="${LOCAL_SCRIPT_URL:-/umami/script.js}"

set_env_var() {
  local file="$1" key="$2" value="$3"
  touch "$file"
  if grep -q "^${key}=" "$file"; then
    if sed --version >/dev/null 2>&1; then
      sed -i "s|^${key}=.*|${key}=${value}|" "$file"
    else
      sed -i '' "s|^${key}=.*|${key}=${value}|" "$file"
    fi
  else
    echo "${key}=${value}" >> "$file"
  fi
}

echo "Starting Umami..."
docker compose up -d umami-db umami

echo "Waiting for Umami..."
for _ in $(seq 1 60); do
  if curl -sf "$UMAMI_URL/api/heartbeat" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

if ! curl -sf "$UMAMI_URL/api/heartbeat" >/dev/null 2>&1; then
  echo "Umami did not become ready. Check: docker compose logs umami umami-db" >&2
  exit 1
fi

TOKEN="$(curl -sf -X POST "$UMAMI_URL/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d "{\"username\":\"$UMAMI_USER\",\"password\":\"$UMAMI_PASSWORD\"}" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])")"

WEBSITES="$(curl -sf "$UMAMI_URL/api/websites" -H "Authorization: Bearer $TOKEN")"
WEBSITE_ID="$(python3 - <<'PY' "$WEBSITES" "$WEBSITE_NAME"
import json, sys
payload = json.loads(sys.argv[1])
name = sys.argv[2]
for site in payload.get("data", []):
    if site.get("name") == name:
        print(site["id"])
        break
PY
)"

if [ -z "$WEBSITE_ID" ]; then
  echo "Creating website $WEBSITE_NAME..."
  CREATE_RESPONSE="$(curl -sf -X POST "$UMAMI_URL/api/websites" \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' \
    -d "{\"name\":\"$WEBSITE_NAME\",\"domain\":\"$WEBSITE_DOMAIN\"}")"
  WEBSITE_ID="$(python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" <<<"$CREATE_RESPONSE")"
fi

ENV_FILE="$ROOT_DIR/.env"
FRONTEND_ENV_FILE="$ROOT_DIR/frontend/.env"

set_env_var "$ENV_FILE" "VITE_UMAMI_SCRIPT_URL" "$PROD_SCRIPT_URL"
set_env_var "$ENV_FILE" "VITE_UMAMI_WEBSITE_ID" "$WEBSITE_ID"

if ! grep -q '^UMAMI_DB_PASSWORD=' "$ENV_FILE"; then
  echo 'UMAMI_DB_PASSWORD=umami' >> "$ENV_FILE"
fi

if ! grep -q '^UMAMI_APP_SECRET=' "$ENV_FILE"; then
  echo "UMAMI_APP_SECRET=$(openssl rand -hex 32)" >> "$ENV_FILE"
fi

cat > "$FRONTEND_ENV_FILE" <<EOF
VITE_UMAMI_SCRIPT_URL=$LOCAL_SCRIPT_URL
VITE_UMAMI_WEBSITE_ID=$WEBSITE_ID
EOF

echo ""
echo "Umami is ready."
echo "  Dashboard:  $UMAMI_URL"
echo "  Login:      $UMAMI_USER / $UMAMI_PASSWORD  (change this in the dashboard)"
echo "  Website ID: $WEBSITE_ID"
echo "  Prod script: $PROD_SCRIPT_URL"
echo "  Local script: $LOCAL_SCRIPT_URL (frontend/.env)"
echo ""
echo "Rebuilding frontend..."
docker compose build frontend
docker compose up -d frontend

echo "Done."
