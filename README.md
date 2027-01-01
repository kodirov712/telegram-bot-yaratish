# Kadr Studio: mavzudan video yasaydigan Telegram bot

## Telefondan o'rnatish (eng oson)
1. `video-bot.zip` ni o'z botingizga Telegram orqali yuboring (bot yoqilmagan paytda).
2. Yangi Ubuntu 24.04 serveriga Termius ilovasi bilan kiring va quyidagini to'liq nusxalab qo'ying:
```bash
cat > /root/o.py <<'X'
import json,os,subprocess,sys,urllib.request as u,zipfile
A=os.getenv("TG","https://api.telegram.org")
t=input("Bot kodi: ").strip();i=input("ID raqamingiz: ").strip()
r=json.load(u.urlopen(f"{A}/bot{t}/getUpdates"))["result"]
d=[m["message"]["document"] for m in r if str(m.get("message",{}).get("from",{}).get("id"))==i and "document" in m["message"]]
if not d: sys.exit("Avval video-bot.zip ni botingizga yuboring")
p=json.load(u.urlopen(f"{A}/bot{t}/getFile?file_id="+d[-1]["file_id"]))["result"]["file_path"]
open("v.zip","wb").write(u.urlopen(f"{A}/file/bot{t}/{p}").read())
zipfile.ZipFile("v.zip").extractall(".")
sys.exit(subprocess.call(["bash","video-bot/setup.sh"],env={**os.environ,"BOT_TOKEN":t,"ADMIN_ID":i}))
X
cd /root && python3 o.py
```
Yangilash ham shunday: yangi zip yuborishdan oldin `cd /root/video-bot && docker compose stop` qiling.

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
nano .env                      # qiymatlarni yozing, hozircha DEMO=1 qolsin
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
1. DEMO rejimida to'ldirish, chek yuborish, tasdiqlash va video olishni sinang.
2. Google narxlarini ko'ring: https://ai.google.dev/gemini-api/docs/pricing. `PRICE_*` qiymatlarini foyda qoladigan qilib qo'ying.
3. Google hisobida oylik xarajat chegarasini belgilang.
4. `DEMO=0` qiling va `docker compose up -d` ni qayta bering.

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
