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
# bot username'ini chiqaradi; kod noto'g'ri bo'lsa xato qaytaradi
bot_name() { T="$1" python3 - <<'P' 2>/dev/null
import json, os, urllib.request
api = os.getenv("TELEGRAM_API") or "https://api.telegram.org"
print(json.load(urllib.request.urlopen(f"{api}/bot{os.environ['T']}/getMe", timeout=20))["result"]["username"])
P
}
TOKEN=$(get BOT_TOKEN)
until [ -n "$TOKEN" ] && NAME=$(bot_name "$TOKEN"); do
  [ -z "$TOKEN" ] || echo "❌ Bu kod to'g'ri kelmadi. BotFather bergan kodni to'liq nusxalang."
  read -rp "1) Bot kodi (BotFather bergan): " TOKEN </dev/tty; TOKEN="${TOKEN//[[:space:]]/}"
done
put BOT_TOKEN "$TOKEN"
echo "✅ Bot topildi: @$NAME"
ID=$(get ADMIN_IDS)
until [[ "$ID" =~ ^[0-9]{5,15}(,[0-9]{5,15})*$ ]]; do
  read -rp "2) ID raqamingiz (@userinfobot bergan): " ID </dev/tty; ID="${ID//[[:space:]]/}"
done
put ADMIN_IDS "$ID"
if [ "$(get CARD_NUMBER)" = "8600 0000 0000 0000" ]; then
  read -rp "3) Karta raqamingiz: " c </dev/tty; put CARD_NUMBER "$c"
  read -rp "4) Kartadagi ism familiya: " c </dev/tty; put CARD_OWNER "$c"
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
    echo; echo "✅ TAYYOR! Telegramda @$NAME ni ochib, /start bosing."; exit 0
  fi
  sleep 2
done
echo "❌ Bot yoqilmadi. Quyidagi xatoni rasmga olib yuboring:"; docker compose logs --tail 20 bot; exit 1
