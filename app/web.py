"""Mini ilova va uning API si. Har so'rov Telegram imzosi (initData) bilan tekshiriladi."""
import json
import logging
from datetime import datetime, timedelta, timezone

from aiogram.utils.web_app import safe_parse_webapp_init_data
from aiohttp import web

from . import ai, config, db, jobs
from .bot import ask_payment
from .db import Refused

log = logging.getLogger(__name__)
routes = web.RouteTableDef()
writing = set()  # hozir ssenariy kutayotganlar


@web.middleware
async def guard(req, handler):
    if not req.path.startswith("/api/"):
        return await handler(req)
    try:
        d = safe_parse_webapp_init_data(config.BOT_TOKEN, req.headers.get("X-Init-Data", ""))
        if not d.user or datetime.now(timezone.utc) - d.auth_date > timedelta(hours=24):
            raise ValueError
    except ValueError:
        return web.json_response({"error": "Ilovani yopib, bot orqali qayta oching."}, status=401)
    req["uid"] = d.user.id
    db.ensure_user(d.user.id, " ".join(filter(None, [d.user.first_name, d.user.last_name])))
    try:
        body = await req.json() if req.method == "POST" else {}
        if not isinstance(body, dict):
            raise ValueError
        req["body"] = body
        return web.json_response(await handler(req))
    except Refused as e:
        return web.json_response({"error": str(e)}, status=400)
    except (KeyError, ValueError, TypeError, IndexError):
        return web.json_response({"error": "So'rov noto'g'ri."}, status=400)


def pick(body, key, options):
    v = body[key]
    if v not in options:
        raise ValueError(key)
    return v


def clean(v, limit, name="Matn", least=1):
    if not isinstance(v, str):
        raise ValueError
    v = " ".join(v.split())
    if len(v) < least:
        raise Refused(f"{name} juda qisqa.")
    if len(v) > limit:
        raise Refused(f"{name} {limit} belgidan oshmasin.")
    return v


def options(d):
    return [{"id": k, "icon": v[0], "name": v[1]} for k, v in d.items()]


@routes.get("/")
async def index(req):
    return web.FileResponse(config.ROOT / "webapp" / "index.html", headers={"Cache-Control": "no-cache"})


@routes.get("/stage.js")
async def stage(req):
    return web.FileResponse(config.ROOT / "webapp" / "stage.js", headers={"Cache-Control": "no-cache", "Content-Type": "text/javascript"})


@routes.get("/api/me")
async def me(req):
    u = db.one("SELECT * FROM users WHERE id=?", req["uid"])
    hist = db.all_("SELECT id,kind,title,price,status,created FROM jobs WHERE user_id=? ORDER BY id DESC LIMIT 30", u["id"])
    return {
        "name": config.BOT_NAME, "demo": config.DEMO, "balance": u["balance"], "history": [dict(h) for h in hist],
        "styles": options(config.STYLES), "voices": options(config.VOICES), "music": options(config.MUSIC),
        "prices": {"video": config.PRICE_SCENE, "premium": config.PRICE_PREMIUM_SCENE, "voice": config.PRICE_VOICE_100},
        "min_topup": config.MIN_TOPUP, "ref_percent": config.REF_PERCENT,
        "ref_link": f"https://t.me/{req.app['username']}?start=r{u['id']}",
        "invited": db.one("SELECT COUNT(*) c FROM users WHERE ref_by=?", u["id"])["c"],
    }


@routes.post("/api/script")
async def script(req):
    uid, b = req["uid"], req["body"]
    kind, mode = pick(b, "kind", ("video", "premium")), pick(b, "mode", ("topic", "text"))
    text = clean(b["text"], 1200, "Mavzu yoki matn", 5)
    if db.drafts_today(uid) >= config.MAX_DRAFTS_PER_DAY:
        raise Refused("Bugungi bepul ssenariylar soni tugadi. Ertaga davom eting.")
    if uid in writing:
        raise Refused("Oldingi ssenariy hali yozilmoqda.")
    writing.add(uid)
    try:
        d = await ai.write_script("premium" if kind == "premium" else mode, text)
    except Exception:
        log.exception("ssenariy xatosi")
        raise Refused("Ssenariy yozilmadi. Mavzuni biroz o'zgartirib, qayta urinib ko'ring.")
    finally:
        writing.discard(uid)
    did = db.new_draft(uid, kind, d)
    return {"id": did, "title": d["title"], "scenes": [{"speaker": s["speaker"], "text": s["text"]} for s in d["scenes"]]}


@routes.post("/api/video")
async def video(req):
    uid, b = req["uid"], req["body"]
    dr = db.get_draft(uid, int(b["draft"]))
    if not dr:
        raise Refused("Ssenariy topilmadi.")
    d, kind = json.loads(dr["data"]), dr["kind"]
    picked = b["scenes"]
    idx = [int(s["i"]) for s in picked]
    if not idx or len(set(idx)) != len(idx) or min(idx) < 0:
        raise Refused("Kamida bitta sahna qoldiring.")
    limit = 120 if kind == "premium" else 400
    d["scenes"] = [{**d["scenes"][i], "text": clean(s["text"], limit, "Sahna matni", 2)} for i, s in zip(idx, picked)]
    d["format"], d["music"] = pick(b, "format", config.FORMATS), pick(b, "music", config.MUSIC)
    if kind == "video":
        d["style"], d["voice"] = pick(b, "style", config.STYLES), pick(b, "voice", config.VOICES)
    price = len(idx) * (config.PRICE_PREMIUM_SCENE if kind == "premium" else config.PRICE_SCENE)
    if b["price"] != price:
        raise Refused("Narx o'zgardi. Ilovani qayta oching.")
    jid = db.start_job(uid, kind, d["title"][:80] or "Video", d, price, dr["id"])
    jobs.queue.put_nowait(jid)
    return {"id": jid}


@routes.post("/api/voice")
async def voice(req):
    b = req["body"]
    text = clean(b["text"], 3000, least=2)
    price = -(-len(text) // 100) * config.PRICE_VOICE_100
    if b["price"] != price:
        raise Refused("Narx o'zgardi. Ilovani qayta oching.")
    jid = db.start_job(req["uid"], "voice", text[:50], {"text": text, "voice": pick(b, "voice", config.VOICES)}, price)
    jobs.queue.put_nowait(jid)
    return {"id": jid}


@routes.post("/api/topup")
async def topup(req):
    amount = int(req["body"]["amount"])
    if not config.MIN_TOPUP <= amount <= config.MAX_TOPUP:
        raise Refused(f"Eng kam summa: {config.MIN_TOPUP} so'm.")
    await ask_payment(req.app["bot"], req["uid"], amount)
    return {"ok": True}


@routes.post("/api/resend")
async def resend(req):
    j = db.job(int(req["body"]["id"]))
    if not j or j["user_id"] != req["uid"] or j["status"] != "done":
        raise Refused("Topilmadi.")
    try:
        ok = await jobs.deliver(req.app["bot"], j)
    except Exception:
        log.exception("qayta yuborish")
        ok = False
    if not ok:
        raise Refused("Yuborib bo'lmadi. Bot bloklanmaganini tekshiring.")
    return {"ok": True}


def make_app(bot, username):
    app = web.Application(middlewares=[guard], client_max_size=1024 * 1024)
    app["bot"], app["username"] = bot, username
    app.add_routes(routes)
    return app
