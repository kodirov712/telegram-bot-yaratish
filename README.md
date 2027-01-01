# Kadr Studio: mavzudan video yasaydigan Telegram bot

## Bepul sinov (faqat tugma bosiladi)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/kodirov712/telegram-bot-yaratish)

Faqat sinov uchun: bepul server 15 daqiqa bo'sh tursa uxlaydi (uyg'onishi ~1 daqiqa) va har safar balans hamda tarix **o'chib ketadi**. Mijozlardan pul olish uchun pastdagi doimiy serverdan foydalaning.

## Telefondan doimiy serverga o'rnatish
Yangi Ubuntu 24.04 serveriga Termius ilovasi bilan `root` bo'lib kiring va shuni qo'ying:
```bash
apt update; apt install -y git; git clone https://github.com/kodirov712/telegram-bot-yaratish bot; bash bot/setup.sh
```
Yangilash: `cd /root/bot && git pull && bash setup.sh`. Sozlama va balanslar saqlanib qoladi.

3D sahna manbasi: `webapp/src/stage.js`, yig'ish: `npm i three esbuild && npx esbuild webapp/src/stage.js --bundle --minify --format=esm --outfile=webapp/stage.js`.

## 1. Kerak bo'ladiganlar
| Nima | Qayerdan |
|---|---|
| `BOT_TOKEN` | @BotFather, `/newbot` |
| `ADMIN_IDS` | @userinfobot sizning ID raqamingizni ko'rsatadi. So'ng o'z botingizga ham `/start` bosing |
| `GEMINI_API_KEY` | https://aistudio.google.com (rasm va video uchun to'lov yoqilgan bo'lishi kerak) |
| Server | Ubuntu VPS, kamida 2 yadro va 4 GB RAM tavsiya etiladi |
| Domen | Mini ilova faqat `https://` da ochiladi |

Token va kalitni hech kimga yubormang, faqat `.env` ga yozing.

## 2. Ishga tushirish (serverda)
```bash
cp .env.example .env
nano .env                      # qiymatlarni yozing, GEMINI_API_KEY hozircha bo'sh qolsin
docker compose up -d --build
docker compose logs -f         # "ishga tushdi" yozuvi chiqadi
```
HTTPS uchun Caddy o'rnating va `/etc/caddy/Caddyfile` ga yozing (domen server IP siga ulangan bo'lsin):
```
bot.sizningdomen.uz {
    reverse_proxy 127.0.0.1:8080
}
```
So'ng `systemctl reload caddy`. `.env` dagi `WEBAPP_URL=https://bot.sizningdomen.uz` bo'ladi.

Kompyuterda, Dockersiz: Python 3.13 va ffmpeg o'rnating, `pip install -r requirements.txt`, `python -m app.main`.
Vaqtinchalik https manzil: `cloudflared tunnel --url http://localhost:8080`.

## 3. Haqiqiy rejimga o'tish
1. Namuna rejimida to'ldirish, chek yuborish, tasdiqlash va video olishni sinang.
2. Google narxlarini ko'ring: https://ai.google.dev/gemini-api/docs/pricing. `PRICE_*` qiymatlarini foyda qoladigan qilib qo'ying.
3. Google hisobida oylik xarajat chegarasini belgilang.
4. `GEMINI_API_KEY` ni yozing va `docker compose up -d` ni qayta bering.

## Admin
- `/admin`: statistika
- `/qosh ID SUMMA`: balansni qo'lda o'zgartirish (ayirish uchun minus)
- Cheklar tugmalar bilan keladi. Avval **bank ilovasida pul tushganini ko'ring**, keyin tasdiqlang: chek rasmini soxtalashtirish oson.

## Bilib qo'ying
- Barcha ma'lumot `data/bot.db` da. Uni muntazam nusxalab turing.
- Ovoz `edge-tts` orqali ishlaydi: bepul, lekin Microsoftning rasmiy API si emas, bir kun to'xtab qolishi mumkin.
- Musiqani dasturning o'zi yaratadi. O'zingiznikini qo'yish uchun `data/music/iliq.wav`, `sirli.wav` yoki `quvnoq.wav` ni almashtiring.
- Uslub qo'shish: `app/config.py`, `STYLES`.
- Test: `python tests/test_e2e.py` (internet va pul kerak emas).
