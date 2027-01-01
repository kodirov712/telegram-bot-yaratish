"""Botni kompyuterda bepul yoqadi: kerakli dasturlarni yuklaydi, token va ID so'raydi, https manzil ochadi."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
ENV = ROOT / ".env"
FFMPEG = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
TUNNEL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


def download(url, dest, name):
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=60) as r, tmp.open("wb") as f:
        total, got = int(r.headers.get("Content-Length") or 0), 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            got += len(chunk)
            print(f"\r  {name}: {got >> 20} / {total >> 20} MB", end="", flush=True)
    print()
    if total and got != total:
        raise OSError("fayl to'liq yuklanmadi")
    tmp.replace(dest)


def tools():
    TOOLS.mkdir(exist_ok=True)
    os.environ["PATH"] = str(TOOLS) + os.pathsep + os.environ["PATH"]
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        z = TOOLS / "ffmpeg.zip"
        download(FFMPEG, z, "Video dasturi")
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if n.endswith(("/bin/ffmpeg.exe", "/bin/ffprobe.exe")):
                    with f.open(n) as src, (TOOLS / n.rsplit("/", 1)[1]).open("wb") as dst:
                        shutil.copyfileobj(src, dst)
        z.unlink()
    if not shutil.which("cloudflared"):
        download(TUNNEL, TOOLS / "cloudflared.exe", "Internet manzil dasturi")


def get(key):
    m = re.search(rf"^{key}=(.*)$", ENV.read_text("utf-8"), re.M)
    return m[1].strip() if m else ""


def put(key, value):
    s = re.sub(rf"^{key}=.*$", lambda _: f"{key}={value}", ENV.read_text("utf-8"), flags=re.M)
    ENV.write_text(s, "utf-8")


def username(token):
    """Bot username'i; token noto'g'ri bo'lsa None."""
    api = os.getenv("TELEGRAM_API") or "https://api.telegram.org"
    try:
        with urllib.request.urlopen(f"{api}/bot{token}/getMe", timeout=30) as r:
            return json.load(r)["result"]["username"]
    except urllib.error.HTTPError as e:
        if e.code in (401, 404):
            return None
        raise


def ask():
    if not ENV.exists():
        shutil.copy(ROOT / ".env.example", ENV)
    token = get("BOT_TOKEN")
    while True:
        if re.fullmatch(r"\d+:[\w-]{30,}", token) and (name := username(token)):
            break
        if token:
            print("  Bu kod to'g'ri kelmadi. BotFather bergan kodni to'liq nusxalang.")
        token = input("\n1) BotFather bergan KODNI shu yerga qo'ying va Enter bosing:\n> ").strip()
    put("BOT_TOKEN", token)
    ids = get("ADMIN_IDS")
    while not re.fullmatch(r"\d{5,15}(,\d{5,15})*", ids):
        ids = input("\n2) ID raqamingizni yozing (@userinfobot bergan raqam) va Enter bosing:\n> ").replace(" ", "")
    put("ADMIN_IDS", ids)
    return name


def tunnel(port):
    p = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    found, ready = [], threading.Event()

    def read():
        for line in p.stderr:
            if not found and (m := re.search(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com", line)):
                found.append(m[0])
                ready.set()
        ready.set()

    threading.Thread(target=read, daemon=True).start()
    ready.wait(60)
    if not found:
        p.kill()
        raise OSError("internet manzil ochilmadi")
    return p, found[0]


def main():
    print("=" * 50 + "\n  BOTNI YOQISH (bepul sinov)\n" + "=" * 50)
    print("\nKerakli dasturlar tekshirilmoqda. Birinchi marta uzoqroq yuklanadi, oynani yopmang.")
    tools()
    name = ask()
    print("\nInternet manzil ochilmoqda...")
    tun, url = tunnel(get("PORT") or 8080)
    put("WEBAPP_URL", url)
    try:
        bot = subprocess.Popen([sys.executable, "-m", "app.main"], cwd=ROOT, env={**os.environ, "HOST": "127.0.0.1"})
        time.sleep(6)
        if bot.poll() is None:
            print("\n" + "=" * 50 + f"\n  TAYYOR! Telegramda @{name} ni oching va /start bosing.\n"
                  "  Shu oyna ochiq tursa, bot ishlaydi. Yopsangiz, to'xtaydi.\n" + "=" * 50 + "\n", flush=True)
        bot.wait()
        print("\nBot to'xtadi.")
    finally:
        tun.terminate()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except OSError as e:
        print(f"\nXATO: {e}\nInternetni tekshirib, qaytadan ishga tushiring.")
        sys.exit(1)
