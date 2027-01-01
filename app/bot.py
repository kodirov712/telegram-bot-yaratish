"""Telegram buyruqlari, to'lov cheklari va admin tugmalari."""
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton as Btn, InlineKeyboardMarkup, Message, WebAppInfo

from . import config, db
from .jobs import tell

router = Router()
router.message.filter(F.chat.type == "private")
is_admin = F.from_user.id.in_(config.ADMIN_IDS)


def som(n):
    return f"{n:,}".replace(",", " ") + " so'm"


def kb(*rows):
    return InlineKeyboardMarkup(inline_keyboard=[list(r) for r in rows])


def open_btn(text="🚀 Boshlash", hash_=""):
    return Btn(text=text, web_app=WebAppInfo(url=config.WEBAPP_URL + "/" + hash_))


def touch(m: Message, ref=None):
    return db.ensure_user(m.from_user.id, m.from_user.full_name, ref)


@router.message(CommandStart())
async def start(m: Message, command: CommandObject):
    a = command.args or ""
    touch(m, int(a[1:]) if a.startswith("r") and a[1:].isdecimal() and len(a) < 18 else None)
    await m.answer(
        f"Assalomu alaykum, {escape(m.from_user.first_name)}! 👋\n\n"
        f"<b>{escape(config.BOT_NAME)}</b> g'oyangizni tayyor videoga aylantiradi:\n\n"
        "1️⃣ Mavzu yoki o'z matningizni yozasiz\n"
        "2️⃣ AI ssenariy tuzadi, siz uni <b>ko'rib, tahrirlaysiz</b>\n"
        "3️⃣ Tasdiqlaysiz, video shu yerga keladi\n\n"
        "Ssenariyni ko'rish bepul. Video chiqmasa, pul balansga qaytadi.\n\n"
        "👇 Boshlash uchun pastdagi <b>«🚀 Boshlash»</b> tugmasini bosing.",
        reply_markup=kb([open_btn()], [Btn(text="💳 Balans", callback_data="bal"), Btn(text="📜 Qoidalar", callback_data="rules")]))


RULES = ("📜 <b>Foydalanish qoidalari</b>\n\n"
         "• Haqiqiy insonlarni ularning roziligisiz tasvirlash, yolg'on xabar, behayo va zo'ravonlik mazmunidagi videolar taqiqlanadi.\n"
         "• Videolar sun'iy intellekt yordamida yaratiladi, e'lon qilishdan oldin tekshirib chiqing.\n"
         "• Video texnik sabab bilan chiqmasa, pul avtomatik ravishda balansga qaytadi.\n"
         "• To'lov chekini administrator tekshiradi. Soxta chek yuborganlar bloklanishi mumkin.")


@router.message(Command("qoidalar"))
async def rules(m: Message):
    await m.answer(RULES)


@router.callback_query(F.data == "rules")
async def rules_cb(c: CallbackQuery):
    await c.message.answer(RULES)
    await c.answer()


async def show_balance(bot: Bot, uid):
    u = db.one("SELECT balance FROM users WHERE id=?", uid)
    sums = [s for s in (10000, 20000, 50000, 100000, 200000) if s >= config.MIN_TOPUP] or [config.MIN_TOPUP]
    b = [Btn(text=som(s), callback_data=f"top:{s}") for s in sums]
    await bot.send_message(uid, f"💳 Balansingiz: <b>{som(u['balance'] if u else 0)}</b>\n\nTo'ldirish summasini tanlang:",
                           reply_markup=kb(*[b[i:i + 2] for i in range(0, len(b), 2)]))


@router.message(Command("balans"))
async def balance(m: Message, bot: Bot):
    touch(m)
    await show_balance(bot, m.from_user.id)


@router.callback_query(F.data == "bal")
async def balance_cb(c: CallbackQuery, bot: Bot):
    await show_balance(bot, c.from_user.id)
    await c.answer()


async def ask_payment(bot: Bot, uid, amount):
    pid = db.new_payment(uid, amount)
    await bot.send_message(
        uid, f"💰 To'lov <b>#{pid}</b>: <b>{som(amount)}</b>\n\nShu kartaga o'tkazing:\n<code>{escape(config.CARD_NUMBER)}</code>\n"
             f"{escape(config.CARD_OWNER)}\n\n📎 Keyin chekni (skrinshot yoki PDF) shu yerga yuboring.")


@router.callback_query(F.data.startswith("top:"))
async def topup_cb(c: CallbackQuery, bot: Bot):
    amount = int(c.data[4:])
    if config.MIN_TOPUP <= amount <= config.MAX_TOPUP:
        db.ensure_user(c.from_user.id, c.from_user.full_name)
        await ask_payment(bot, c.from_user.id, amount)
    await c.answer()


@router.message(F.photo | F.document)
async def receipt(m: Message, bot: Bot):
    touch(m)
    doc = m.document
    if doc and doc.mime_type != "application/pdf" and not (doc.mime_type or "").startswith("image/"):
        return await m.answer("Chekni rasm yoki PDF ko'rinishida yuboring.")
    p, dup = db.attach_receipt(m.from_user.id, doc.file_unique_id if doc else m.photo[-1].file_unique_id)
    if not p:
        return await m.answer("Avval to'ldirish summasini tanlang, keyin chekni yuboring: /balans")
    user = m.from_user
    cap = (f"🧾 To'lov <b>#{p['id']}</b>: <b>{som(p['amount'])}</b>\n"
           f"👤 {escape(user.full_name)} {('@' + user.username) if user.username else ''}\nID: <code>{user.id}</code>"
           + ("\n\n🚨 <b>DIQQAT: aynan shu fayl avval ham yuborilgan!</b>" if dup else ""))
    ok = 0
    for a in config.ADMIN_IDS:
        try:
            await m.copy_to(a, caption=cap, parse_mode="HTML", reply_markup=kb(
                [Btn(text="✅ Pul tushdi", callback_data=f"pay:1:{p['id']}"), Btn(text="❌ Rad etish", callback_data=f"pay:0:{p['id']}")]))
            ok += 1
        except Exception:
            pass
    if ok:
        await m.answer("✅ Chek qabul qilindi. Administrator tekshirgach, xabar keladi.")
    else:
        await m.answer(f"Chek saqlandi (#{p['id']}), lekin administratorga yetkazib bo'lmadi. Keyinroq bog'lanamiz.")


@router.callback_query(F.data.startswith("pay:"), is_admin)
async def decide(c: CallbackQuery, bot: Bot):
    _, yes, pid = c.data.split(":")
    p, ref = db.decide_payment(int(pid), yes == "1")
    if not p:
        return await c.answer("Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
    await c.answer("Bajarildi")
    if yes == "1":
        bal = db.one("SELECT balance FROM users WHERE id=?", p["user_id"])["balance"]
        await tell(bot, p["user_id"], f"✅ To'lov tasdiqlandi: +{som(p['amount'])}\nBalans: <b>{som(bal)}</b>", reply_markup=kb([open_btn()]))
        if ref:
            await tell(bot, ref[0], f"🎁 Do'stingiz hisobini to'ldirdi, sizga +{som(ref[1])} bonus!")
    else:
        await tell(bot, p["user_id"], f"❌ To'lov #{pid} tasdiqlanmadi. Chekni tekshirib, qaytadan yuboring: /balans")
    mark = "✅ TASDIQLANDI" if yes == "1" else "❌ RAD ETILDI"
    try:
        await c.message.edit_caption(caption=f"To'lov #{pid}, {som(p['amount'])}, ID {p['user_id']}\n{mark}")
    except Exception:
        pass


@router.message(Command("admin"), is_admin)
async def admin(m: Message):
    s = db.stats()
    await m.answer(f"📊 <b>Statistika</b>\n\n👥 Foydalanuvchilar: {s['users']} (bugun +{s['today']})\n"
                   f"💰 Tushum: {som(s['income'])} (30 kunda {som(s['income30'])})\n🧾 Tekshirilmagan cheklar: {s['review']}\n"
                   f"🎬 Tayyor: {s['done']}, xato: {s['failed']}\n🏦 Foydalanuvchilar balansida: {som(s['owed'])}\n\n"
                   "Balansni qo'lda o'zgartirish:\n<code>/qosh ID SUMMA</code> (ayirish uchun minus bilan)"
                   + ("\n\n🧪 <b>Namuna rejimi</b>: GEMINI_API_KEY qo'yilmagan." if config.DEMO else ""))


@router.message(Command("qosh"), is_admin)
async def add(m: Message, command: CommandObject, bot: Bot):
    try:
        uid, amount = map(int, (command.args or "").split())
    except ValueError:
        return await m.answer("Shunday yozing: <code>/qosh 123456789 50000</code>")
    if abs(amount) > config.MAX_TOPUP or not db.credit(uid, amount, f"admin {m.from_user.id}"):
        return await m.answer("Bajarilmadi: foydalanuvchi topilmadi yoki summa noto'g'ri.")
    await m.answer("✅ Bajarildi")
    await tell(bot, uid, f"💳 Balansingiz o'zgardi: {'+' if amount > 0 else '−'}{som(abs(amount))}")


@router.message()
async def other(m: Message):
    touch(m)
    await m.answer("Video yasash uchun pastdagi tugmani bosing 👇", reply_markup=kb([open_btn()]))
