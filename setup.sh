#!/bin/bash
# Serverga (Ubuntu) bir martada o'rnatadi. Qayta ishga tushirsa, yangilaydi: .env va data saqlanib qoladi.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ "$(id -u)" = 0 ] || { echo "root bo'lib kiring"; exit 1; }
[ -f .env ] || cp .env.example .env
chmod 600 .env
get() { sed -n "s/^$1=//p" .env | head -1; }
put() { V="$2" python3 - "$1" <<'P'
import os, re, sys
s = open(".env", encoding="utf-8").read()
s = re.sub(rf"^{sys.argv[1]}=.*$", lambda _: f"{sys.argv[1]}={os.environ['V']}", s, flags=re.M)
open(".env", "w", encoding="utf-8").write(s)
P
}
[ -z "${BOT_TOKEN:-}" ] || put BOT_TOKEN "$BOT_TOKEN"
[ -z "${ADMIN_ID:-}" ] || put ADMIN_IDS "$ADMIN_ID"
if [ "$(get CARD_NUMBER)" = "8600 0000 0000 0000" ]; then
  read -rp "Karta raqamingiz: " c </dev/tty; put CARD_NUMBER "$c"
  read -rp "Kartadagi ism familiya: " c </dev/tty; put CARD_OWNER "$c"
fi
echo ">>> Dasturlar o'rnatilmoqda (5-10 daqiqa)..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -yq docker.io docker-compose-v2 caddy curl
IP=$(curl -4fsS https://api.ipify.org)
HOST="${IP//./-}.sslip.io"
printf '%s {\n    reverse_proxy 127.0.0.1:8080\n}\n' "$HOST" > /etc/caddy/Caddyfile
systemctl restart caddy
put WEBAPP_URL "https://$HOST"
docker compose up -d --build
for _ in $(seq 30); do
  if docker compose logs bot 2>&1 | grep -q "ishga tushdi"; then
    echo; echo "✅ TAYYOR! Telegramda botingizni ochib, /start bosing."; exit 0
  fi
  sleep 2
done
echo "❌ Bot yoqilmadi. Quyidagi xatoni rasmga olib yuboring:"; docker compose logs --tail 20 bot; exit 1
