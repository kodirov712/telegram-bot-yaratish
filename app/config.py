import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _int(name, default):
    return int(os.getenv(name) or default)


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x]
WEBAPP_URL = (os.getenv("WEBAPP_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
WEBHOOK = os.getenv("WEBHOOK") == "1"  # Telegram o'zi chaqiradi: uxlab qolgan bepul server xabar kelganda uyg'onadi
LITE = os.getenv("LITE") == "1"  # kuchsiz server: kichikroq video, kamroq xotira
TELEGRAM_API = os.getenv("TELEGRAM_API", "")  # faqat test yoki o'z Bot API serveri uchun

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
DEMO = not GEMINI_API_KEY or os.getenv("FORCE_DEMO") == "1"  # kalit qo'yilsa, haqiqiy rejim o'zi yoqiladi
GEMINI_BASE_URL = os.getenv("GEMINI_BASE_URL", "")
TEXT_MODEL = os.getenv("TEXT_MODEL") or "gemini-helium"
IMAGE_MODEL = os.getenv("IMAGE_MODEL") or "gemini-3.1-flash-lite-image"
VIDEO_MODEL = os.getenv("VIDEO_MODEL") or "gemini-omni-1.2-flash"

CARD_NUMBER = os.getenv("CARD_NUMBER", "")
CARD_OWNER = os.getenv("CARD_OWNER", "")
MIN_TOPUP = _int("MIN_TOPUP", 10000)
MAX_TOPUP = 10_000_000
PRICE_SCENE = _int("PRICE_SCENE", 1000)
PRICE_PREMIUM_SCENE = _int("PRICE_PREMIUM_SCENE", 16000)
PRICE_VOICE_100 = _int("PRICE_VOICE_100", 100)
# Namuna rejimida hammaga soxta balans; haqiqiy rejimda sovg'a START_GIFT, adminlarga esa sinash uchun 50 000
START_GIFT = 50000 if DEMO else _int("START_GIFT", 0)
ADMIN_GIFT = 50000
REF_PERCENT = _int("REF_PERCENT", 10)

BOT_NAME = os.getenv("BOT_NAME") or "Kadr Studio"
HOST = os.getenv("HOST") or "0.0.0.0"
PORT = _int("PORT", 8080)
WORKERS = _int("WORKERS", 2)
DATA = Path(os.getenv("DATA_DIR") or "data")
if not DATA.is_absolute():
    DATA = ROOT / DATA

PREMIUM_SECONDS = 8
MAX_DRAFTS_PER_DAY = 30
MAX_ACTIVE_JOBS = 2

STYLES = {
    "multfilm3d": ("🧸", "3D multfilm", "high-end 3D CGI animated feature film still, detailed character modelling, big expressive eyes, subsurface skin, realistic fabric and hair, soft global illumination, volumetric light, rich colors, sharp focus"),
    "miniatura": ("🕌", "Sharq miniatyurasi", "Central Asian Timurid miniature painting, gold leaf, ornate patterns, flat perspective"),
    "akvarel": ("🎨", "Akvarel", "delicate watercolor illustration on textured paper, soft edges"),
    "kino": ("🎞", "Kino", "cinematic photorealistic film still, dramatic lighting, shallow depth of field"),
    "anime": ("🌸", "Anime", "detailed anime illustration, vivid sky, clean line art"),
    "plastilin": ("🧱", "Plastilin", "handmade claymation, visible fingerprints, miniature set"),
    "komiks": ("💥", "Komiks", "bold comic book art, halftone dots, strong ink outlines, no speech bubbles"),
    "qogoz": ("✂️", "Qog'oz applikatsiya", "layered paper cut-out diorama, soft shadows"),
    "retro": ("📼", "Retro plakat", "mid-century screen printed poster, limited palette, grain"),
    "minimal": ("⬜", "Minimal", "minimal flat vector illustration, generous negative space, three colors"),
    "reklama": ("🛍", "Reklama", "premium commercial product photography, studio lighting, clean background"),
    "tabrik": ("🎉", "Tabrik", "warm festive illustration, flowers, golden bokeh, celebration"),
}
VOICES = {
    "madina": ("👩", "Madina", "uz-UZ-MadinaNeural"),
    "sardor": ("👨", "Sardor", "uz-UZ-SardorNeural"),
}
MUSIC = {"yoq": ("🔇", "Musiqasiz"), "iliq": ("🌤", "Iliq"), "sirli": ("🌙", "Sirli"), "quvnoq": ("🎈", "Quvnoq")}
FORMATS = {"9:16": (576, 1024), "16:9": (1024, 576)} if LITE else {"9:16": (720, 1280), "16:9": (1280, 720)}


def check():
    """Ishga tushishdan oldin sozlamalarni tekshiradi."""
    err = []
    if not BOT_TOKEN:
        err.append("BOT_TOKEN yozilmagan")
    if not ADMIN_IDS:
        err.append("ADMIN_IDS yozilmagan (busiz to'lovlarni hech kim tasdiqlay olmaydi)")
    if not WEBAPP_URL.startswith("https://") and not TELEGRAM_API:
        err.append("WEBAPP_URL https:// bilan boshlanishi kerak")
    if err:
        raise SystemExit("❌ .env faylini to'g'rilang:\n - " + "\n - ".join(err))
