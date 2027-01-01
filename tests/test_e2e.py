"""Butun bot soxta Telegram va soxta Gemini serverlari bilan sinovdan o'tadi (internet va pul kerak emas).
Ishga tushirish: python tests/test_e2e.py   (bepul server rejimi: WEBHOOK=1 LITE=1 python tests/test_e2e.py)"""
import asyncio, base64, hashlib, hmac, json, os, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlencode

TOKEN = "123456:TESTTESTTESTTESTTESTTESTTESTTESTTES"
TMP = tempfile.mkdtemp()
KEEP = os.getenv("KEEP")  # tayyor videolarni shu papkaga saqlash
os.environ.update(BOT_TOKEN=TOKEN, ADMIN_IDS="1", WEBAPP_URL="https://example.test", TELEGRAM_API="http://127.0.0.1:9101",
                  GEMINI_BASE_URL="http://127.0.0.1:9102", GEMINI_API_KEY="k", DEMO="0", PORT="9100", DATA_DIR=TMP, WELCOME_BONUS="0",
                  PRICE_SCENE="1000", PRICE_PREMIUM_SCENE="16000", PRICE_VOICE_100="100", MIN_TOPUP="10000", REF_PERCENT="10",
                  NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import aiohttp
from aiohttp import web
import edge_tts
from app import config, db, jobs, main as app_main

updates, calls, gem, uid_n = asyncio.Queue(), [], [], [0]
fail_images = False


async def tg(req):
    m = req.path.rsplit("/", 1)[1]
    p = {}
    if req.method == "POST":
        for k, v in (await req.post()).items():
            p[k] = v.file.read() if hasattr(v, "file") else v
    if m == "getUpdates":
        try:
            return web.json_response({"ok": True, "result": [await asyncio.wait_for(updates.get(), 1)]})
        except asyncio.TimeoutError:
            return web.json_response({"ok": True, "result": []})
    calls.append((m, p))
    if m == "getMe":
        r = {"id": 123456, "is_bot": True, "first_name": "b", "username": "test_bot",
             **{k: False for k in ("can_join_groups can_read_all_group_messages supports_guest_queries supports_inline_queries "
                "needs_inline_query_location can_connect_to_business has_main_web_app has_topics_enabled allows_users_to_create_topics "
                "has_topic_sidebar can_manage_bots supports_join_request_queries").split()}}
    elif m in ("sendMessage", "sendVideo", "sendAudio"):
        r = {"message_id": len(calls), "date": 1, "chat": {"id": int(p["chat_id"]), "type": "private"}}
        f = {"file_id": f"F{len(calls)}", "file_unique_id": "u", "duration": 1, "width": 1, "height": 1}
        if m != "sendMessage":
            r[m[4:].lower()] = f
    elif m == "copyMessage":
        r = {"message_id": 5}
    else:
        r = True
    return web.json_response({"ok": True, "result": r})


def ffm(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
    return Path(a[-1]).read_bytes()


async def gemini(req):
    if req.method == "GET":
        gem.append(("download", str(req.rel_url)))
        return web.Response(body=CLIP)
    b = await req.json()
    gem.append((b["model"], b))
    kind = b["response_format"]["type"]
    if kind == "text":
        prem = "premium" if "2 ta qahramon" in b["system_instruction"] else ""
        c = {"type": "text", "text": json.dumps({"title": "Test <b> & sarlavha", "characters": [{"name": "Bobo", "look": "old man"}],
             "scenes": [{"speaker": "Bobo" if prem else "Diktor", "text": f"Bu {i}-sahna uchun o'zbekcha matn, do'stlar!", "visual": f"v{i}"} for i in range(4)]})}
    elif kind == "image":
        if fail_images:
            return web.json_response({"error": {"code": 400, "message": "blocked", "status": "INVALID_ARGUMENT"}}, status=400)
        c = {"type": "image", "mime_type": "image/png", "data": base64.b64encode(IMG).decode()}
    else:
        c = {"type": "video", "mime_type": "video/mp4", "uri": "https://generativelanguage.googleapis.com/v1beta/files/abc:download?alt=media"}
    return web.json_response({"id": "i1", "object": "interaction", "status": "completed", "model": b["model"],
                              "steps": [{"type": "model_output", "content": [c]}]})


class FakeTTS:
    def __init__(self, text, voice, boundary):
        assert voice.startswith("uz-UZ") and boundary == "WordBoundary"
        self.text = text

    async def stream(self):
        yield {"type": "audio", "data": MP3}
        for i, w in enumerate(self.text.split()):
            yield {"type": "WordBoundary", "offset": i * 3e6, "duration": 2.5e6, "text": w}


async def serve(handler, port):
    a = web.Application(client_max_size=10**9)
    a.router.add_route("*", "/{x:.*}", handler)
    r = web.AppRunner(a)
    await r.setup()
    await web.TCPSite(r, "127.0.0.1", port).start()


def user(i):
    return {"id": i, "is_bot": False, "first_name": f"U<{i}>"}


async def send(u):
    """Yangilikni polling navbatiga yoki webhook manziliga beradi."""
    if not config.WEBHOOK:
        return await updates.put(u)
    hook = next(p for m, p in calls if m == "setWebhook")
    async with aiohttp.ClientSession() as s:
        for sec, code in (("x", 401), (hook["secret_token"], 200)):
            async with s.post("http://127.0.0.1:9100/telegram", json=u, headers={"X-Telegram-Bot-Api-Secret-Token": sec}) as r:
                assert r.status == code, r.status


async def push(i, **msg):
    uid_n[0] += 1
    await send({"update_id": uid_n[0], "message": {"message_id": uid_n[0], "date": 1, "from": user(i), "chat": {"id": i, "type": "private"}, **msg}})


async def cmd(i, text):
    await push(i, text=text, entities=[{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}])


async def press(i, data):
    uid_n[0] += 1
    await send({"update_id": uid_n[0], "callback_query": {"id": "1", "from": user(i), "chat_instance": "1", "data": data,
                       "message": {"message_id": 1, "date": 1, "chat": {"id": i, "type": "private"}}}})


def init_data(i, token=TOKEN, age=0):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps(user(i))}
    key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(key, "\n".join(f"{k}={d[k]}" for k in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urlencode(d)


async def api(i, path, body=None, init=None):
    async with aiohttp.ClientSession(headers={"X-Init-Data": init or init_data(i)}) as s:
        async with s.request("POST" if body is not None else "GET", f"http://127.0.0.1:9100/api/{path}", json=body) as r:
            return r.status, await r.json()


async def until(f, sec=15):
    for _ in range(sec * 20):
        if x := f():
            return x
        await asyncio.sleep(0.05)
    raise AssertionError("kutilgan natija bo'lmadi")


bal = lambda i: db.one("SELECT balance FROM users WHERE id=?", i)["balance"]
said = lambda i, t: any(m == "sendMessage" and p["chat_id"] == str(i) and t in p["text"] for m, p in calls)


async def pay(i, amount, uid, approve=True):
    assert (await api(i, "topup", {"amount": amount}))[0] == 200
    n = sum(m == "copyMessage" for m, _ in calls)
    await push(i, photo=[{"file_id": "f", "file_unique_id": uid, "width": 1, "height": 1}])
    await until(lambda: sum(m == "copyMessage" for m, _ in calls) > n)
    pid = db.one("SELECT MAX(id) m FROM payments")["m"]
    await press(1, f"pay:{int(approve)}:{pid}")
    await until(lambda: db.one("SELECT status FROM payments WHERE id=?", pid)["status"] != "review")
    return pid


async def test():
    global fail_images
    await cmd(10, "/start")
    await until(lambda: said(10, "Assalomu"))
    await cmd(20, "/start r10")
    await until(lambda: said(20, "Assalomu"))
    # imzo
    assert (await api(10, "me", init=init_data(10, token="1:bad")))[0] == 401
    assert (await api(10, "me", init=init_data(10, age=90000)))[0] == 401
    # chek so'ralmagan bo'lsa qabul qilinmaydi, begona odam tasdiqlay olmaydi
    await push(20, photo=[{"file_id": "f", "file_unique_id": "zz", "width": 1, "height": 1}])
    await until(lambda: said(20, "Avval to'ldirish"))
    assert (await api(20, "topup", {"amount": 5}))[0] == 400
    pid = await pay(20, 100000, "chek1")
    await until(lambda: said(10, "bonus"))
    assert (bal(20), bal(10)) == (100000, 10000)
    await press(1, f"pay:1:{pid}")            # ikkinchi bosish
    await api(20, "topup", {"amount": 50000})
    await push(20, photo=[{"file_id": "f", "file_unique_id": "chek1", "width": 1, "height": 1}])  # takror chek
    await until(lambda: any(m == "copyMessage" and "DIQQAT" in p["caption"] for m, p in calls))
    p2 = db.one("SELECT MAX(id) m FROM payments")["m"]
    await press(20, f"pay:1:{p2}")            # admin emas
    await asyncio.sleep(0.5)
    assert bal(20) == 100000
    await press(1, f"pay:0:{p2}")
    await until(lambda: said(20, "tasdiqlanmadi"))
    assert bal(20) == 100000
    print("ok: to'lov, bonus, takror chek, begona admin")

    # oddiy video: sahnalar tahrirlangan va tartibi o'zgargan
    st, d = await api(20, "script", {"kind": "video", "mode": "topic", "text": "Bobo va nevara"})
    assert st == 200 and len(d["scenes"]) == 4 and "visual" not in d["scenes"][0], d
    body = {"draft": d["id"], "scenes": [{"i": 2, "text": "Birinchi bo'ldi bu {sahna} endi"}, {"i": 0, "text": d["scenes"][0]["text"]}],
            "style": "akvarel", "voice": "madina", "music": "iliq", "format": "9:16", "price": 2000}
    assert (await api(10, "video", body))[0] == 400               # begona qoralama
    assert (await api(20, "video", {**body, "price": 1}))[0] == 400
    assert (await api(20, "video", {**body, "scenes": []}))[0] == 400
    assert (await api(20, "video", {**body, "scenes": [{"i": -1, "text": "salom"}]}))[0] == 400
    assert (await api(20, "video", {**body, "style": "x"}))[0] == 400
    rs = await asyncio.gather(*[api(20, "video", body) for _ in range(5)])
    assert sorted(r[0] for r in rs) == [200, 400, 400, 400, 400], rs   # ikki marta bosish
    v = await until(lambda: next((p for m, p in calls if m == "sendVideo"), None), 25)
    f = Path(KEEP or TMP) / "oddiy.mp4"
    f.write_bytes(next(x for x in v.values() if isinstance(x, bytes)))
    assert bal(20) == 98000 and [g[1]["input"][:2] for g in gem if g[0] == config.IMAGE_MODEL] != []
    print("ok: oddiy video", probe(f))

    n = len(calls)
    jid = db.one("SELECT MAX(id) m FROM jobs")["m"]
    await until(lambda: db.job(jid)["file_id"])
    assert (await api(20, "resend", {"id": jid}))[0] == 200 and (await api(10, "resend", {"id": jid}))[0] == 400
    assert calls[n][0] == "sendVideo" and calls[n][1]["video"].startswith("F")

    # premium
    st, d = await api(20, "script", {"kind": "premium", "mode": "topic", "text": "Suvaraklar oilasi"})
    st, r = await api(20, "video", {"draft": d["id"], "scenes": [{"i": i, "text": s["text"]} for i, s in enumerate(d["scenes"])][:2],
                                    "music": "sirli", "format": "16:9", "price": 32000})
    assert st == 200, r
    await until(lambda: db.job(r["id"])["file_id"], 25)
    f = Path(KEEP or TMP) / "premium.mp4"
    f.write_bytes([x for m, p in calls if m == "sendVideo" for x in p.values() if isinstance(x, bytes)][-1])
    assert bal(20) == 66000
    vb = next(g[1] for g in gem if g[0] == config.VIDEO_MODEL)
    assert vb["response_format"]["duration"] == "8s" and [c["type"] for c in vb["input"][0]["content"]] == ["image", "text"]
    print("ok: premium", probe(f))

    st, r = await api(20, "voice", {"text": "a" * 101, "voice": "sardor", "price": 200})
    await until(lambda: db.job(r["id"])["file_id"])
    assert bal(20) == 65800
    print("ok: ovoz")

    # AI rad etsa — pul bir marta qaytadi va ssenariy qayta ishlatiladi
    fail_images = True
    st, d = await api(20, "script", {"kind": "video", "mode": "text", "text": "Mening matnim"})
    b2 = {**body, "draft": d["id"], "scenes": [{"i": 0, "text": "salom dunyo"}], "price": 1000}
    st, r = await api(20, "video", b2)
    await until(lambda: said(20, "tayyorlanmadi"))
    assert bal(20) == 65800 and not db.fail_job(r["id"]) and bal(20) == 65800
    fail_images = False
    assert (await api(20, "video", b2))[0] == 200
    await until(lambda: db.one("SELECT COUNT(*) c FROM jobs WHERE status='done'")["c"] == 4)
    # balans yetmasa
    st, d = await api(30, "script", {"kind": "video", "mode": "topic", "text": "Pulsiz odam"})
    st, r = await api(30, "video", {**b2, "draft": d["id"]})
    assert st == 400 and "Balans" in r["error"]
    # hisob-kitob mos keladi
    for u in db.all_("SELECT * FROM users"):
        assert u["balance"] == (db.one("SELECT SUM(amount) s FROM ledger WHERE user_id=?", u["id"])["s"] or 0)
    # uzilishdan keyin tiklanish
    jid = db.start_job(20, "voice", "t", {"text": "salom", "voice": "sardor"}, 100)
    db.set_running(jid)
    before = bal(20)
    await jobs.recover(app_main.Bot(TOKEN, session=app_main.AiohttpSession(api=app_main.TelegramAPIServer.from_base(config.TELEGRAM_API))))
    assert bal(20) == before + 100
    await cmd(20, "/admin")
    await cmd(1, "/admin")
    await until(lambda: said(1, "Statistika"))
    assert not said(20, "Statistika")
    print("ok: xato, pul qaytishi, hisob-kitob, tiklanish, admin\nHAMMASI O'TDI")


def probe(f):
    return subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,duration", "-of", "csv=p=0", f], text=True).split()


async def main():
    await serve(tg, 9101)
    await serve(gemini, 9102)
    edge_tts.Communicate = FakeTTS
    t = asyncio.create_task(app_main.main())
    await asyncio.sleep(1.5)
    if t.done():
        t.result()
    if os.getenv("HOLD"):  # mini ilovani brauzerda ko'rish uchun
        db.ensure_user(20, "Test"); db.credit(20, 150000, "test")
        print("INIT", init_data(20), flush=True)
        return await t
    try:
        await test()
    finally:
        t.cancel()

if __name__ == "__main__":
    IMG = ffm("-f", "lavfi", "-i", "testsrc2=s=720x1280", "-frames:v", "1", f"{TMP}/i.png")
    MP3 = ffm("-f", "lavfi", "-i", "sine=f=300:d=2.5", f"{TMP}/a.mp3")
    CLIP = ffm("-f", "lavfi", "-i", "testsrc2=s=1280x720:d=3", "-f", "lavfi", "-i", "sine=d=3", "-pix_fmt", "yuv420p", f"{TMP}/c.mp4")
    asyncio.run(main())
