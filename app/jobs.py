"""Navbat: buyurtmani bajaradi, xato bo'lsa pulni qaytaradi."""
import asyncio
import json
import logging
import shutil
from html import escape

from aiogram.types import FSInputFile

from . import ai, config, db, media

log = logging.getLogger(__name__)
queue: asyncio.Queue = asyncio.Queue()


def out_dir():
    p = config.DATA / "out"
    p.mkdir(parents=True, exist_ok=True)
    return p


def out_path(j):
    return out_dir() / f"{j['id']}.{'mp3' if j['kind'] == 'voice' else 'mp4'}"


def cast(d):
    return "; ".join(f"{c['name']}: {c['look']}" for c in d["characters"])


async def build_video(d, work, out, say):
    style = config.STYLES[d["style"]][2]
    who = f" Recurring characters, keep identical: {cast(d)}." if d["characters"] else ""
    gate = asyncio.Semaphore(3)

    async def prepare(i, s):
        async with gate:
            img, mp3 = work / f"{i}.img", work / f"{i}.mp3"
            prompt = f"{s['visual']}.{who} Style: {style}. No text, letters, logos or watermarks."
            words, _ = await asyncio.gather(ai.speak(s["text"], d["voice"], mp3), ai.make_image(prompt, d["format"], img))
            await count()
            return img, mp3, words

    count = counter(say, "🎨 Rasm va ovoz", len(d["scenes"]))
    parts = await gather_all([prepare(i, s) for i, s in enumerate(d["scenes"])])
    await say("🎞 Montaj qilinmoqda, ozgina qoldi...")
    clips, lines, t = [], [], 0.0
    for i, ((img, mp3, words), s) in enumerate(zip(parts, d["scenes"])):
        clip = work / f"c{i}.mp4"
        n = await media.scene(img, mp3, d["format"], i, clip)
        lines += [(t + a, t + b, x) for a, b, x in media.chunks(s["text"], words, n)]
        clips.append(clip)
        t += n
    await media.assemble(clips, lines, d["format"], d["music"], out)


async def build_premium(d, work, out, say):
    ref = work / "ref.img"
    await ai.make_image(f"Character reference sheet on a plain background, full body, photorealistic cinematic look. {cast(d)}. "
                        "No text.", d["format"], ref)
    gate = asyncio.Semaphore(2)

    async def shot(i, s):
        async with gate:
            raw, clip = work / f"r{i}.mp4", work / f"c{i}.mp4"
            await ai.make_clip(
                f"Use the reference image only for the characters' identity, not as the first frame. {s['visual']}. "
                f"Characters: {cast(d)}. {s['speaker']} says in Uzbek, with clear lip sync: \"{s['text']}\" "
                "No other dialogue, no narrator, no on-screen text, no music. Cinematic, realistic, natural ambient sound.",
                d["format"], ref, raw)
            n = await media.normalize(raw, d["format"], clip)
            await count()
            return clip, n

    count = counter(say, "🎥 Kadrlar", len(d["scenes"]))
    clips = await gather_all([shot(i, s) for i, s in enumerate(d["scenes"])])
    await say("🎞 Montaj qilinmoqda, ozgina qoldi...")
    await media.assemble([c for c, _ in clips], [], d["format"], d["music"], out)


def counter(say, label, total):
    done = 0

    async def step():
        nonlocal done
        done += 1
        await say(f"{label}: {done}/{total} {'🟩' * done}{'⬜' * (total - done)}")
    return step


async def gather_all(coros):
    """Birinchi xatoda qolganlarini to'xtatadi — ortiqcha pullik so'rov ketmasin."""
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(c) for c in coros]
    return [t.result() for t in tasks]


async def deliver(bot, j):
    """Tayyor faylni yuboradi. file_id bo'lsa qayta yuklamaydi."""
    path = out_path(j)
    f = j["file_id"] or (FSInputFile(path, filename=f"video_{j['id']}{path.suffix}") if path.exists() else None)
    if f is None:
        return False
    cap = f"✅ <b>{escape(j['title'])}</b>"
    if j["kind"] == "voice":
        m = await bot.send_audio(j["user_id"], f, caption=cap, title=j["title"][:60], request_timeout=300)
        fid = m.audio.file_id if m.audio else None
    else:
        w, h = config.FORMATS[json.loads(j["data"])["format"]]
        m = await bot.send_video(j["user_id"], f, caption=cap, width=w, height=h, supports_streaming=True, request_timeout=300)
        fid = m.video.file_id if m.video else None
    if fid:
        db.set_file(j["id"], fid)
        path.unlink(missing_ok=True)
    return True


async def tell(bot, uid, text, **kw):
    try:
        return await bot.send_message(uid, text, **kw)
    except Exception as e:
        log.warning("%s ga xabar ketmadi: %s", uid, e)


async def process(bot, jid):
    j = db.job(jid)
    if not j or j["status"] != "queued":
        return
    db.set_running(jid)
    d = json.loads(j["data"])
    work = config.DATA / "work" / str(jid)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    status = await tell(bot, j["user_id"], "⏳ Buyurtmangiz boshlandi...")

    async def say(text):
        try:
            await status.edit_text(text)
        except Exception:  # holat xabari videoga xalaqit bermasin
            pass

    try:
        out = work / "final.mp4"
        if j["kind"] == "voice":
            out = work / "final.mp3"
            await ai.speak(d["text"], d["voice"], out)
        else:
            await (build_premium if j["kind"] == "premium" else build_video)(d, work, out, say)
        shutil.move(out, out_path(j))
        db.finish_job(jid)
    except Exception as e:
        log.exception("ish #%s bajarilmadi", jid)
        if db.fail_job(jid):
            await tell(bot, j["user_id"], f"😔 «{escape(j['title'])}» tayyorlanmadi.\n"
                       f"💰 {j['price']:,} so'm balansingizga qaytarildi. Birozdan keyin qayta urinib ko'ring.".replace(",", " "))
            why = getattr(e, "exceptions", [e])[0]
            for a in config.ADMIN_IDS:
                await tell(bot, a, f"⚠️ Ish #{jid} xatosi: <code>{escape(str(why)[:500])}</code>")
        return
    finally:
        shutil.rmtree(work, ignore_errors=True)
        if status:
            try:
                await status.delete()
            except Exception:
                pass
    for i in range(3):
        try:
            await deliver(bot, db.job(jid))
            return
        except Exception as e:
            log.warning("ish #%s yuborilmadi (%s): %s", jid, i + 1, e)
            await asyncio.sleep(5 * (i + 1))


async def worker(bot):
    while True:
        jid = await queue.get()
        try:
            await process(bot, jid)
        except Exception:
            log.exception("navbat xatosi")
        finally:
            queue.task_done()


async def recover(bot):
    """Bot o'chib qolgan paytdagi ishlar: boshlanmaganlari davom etadi, yarim qolganlariga pul qaytadi."""
    for j in db.all_("SELECT * FROM jobs WHERE status='running'"):
        if db.fail_job(j["id"]):
            await tell(bot, j["user_id"], f"⚠️ Texnik uzilish: «{escape(j['title'])}» to'xtab qoldi, pulingiz balansga qaytarildi.")
    for j in db.all_("SELECT id FROM jobs WHERE status='queued' ORDER BY id"):
        queue.put_nowait(j["id"])
