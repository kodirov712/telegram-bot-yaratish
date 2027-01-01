"""SQLite. Pulga oid har bir o'zgarish bitta tranzaksiyada va holat tekshiruvi bilan bajariladi."""
import json
import sqlite3

from . import config

con: sqlite3.Connection = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT, balance INTEGER NOT NULL DEFAULT 0 CHECK(balance>=0),
  ref_by INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ledger(
  id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER, reason TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS payments(
  id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER,
  status TEXT NOT NULL DEFAULT 'waiting', -- waiting, review, approved, rejected, cancelled
  file_uid TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS drafts(
  id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, data TEXT, used INTEGER DEFAULT 0,
  created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS jobs(
  id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT, title TEXT, data TEXT, draft_id INTEGER,
  price INTEGER, status TEXT NOT NULL DEFAULT 'queued', -- queued, running, done, failed
  file_id TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS jobs_user ON jobs(user_id, id);
"""


def init():
    global con
    config.DATA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA / "bot.db")
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)


def one(sql, *a):
    return con.execute(sql, a).fetchone()


def all_(sql, *a):
    return con.execute(sql, a).fetchall()


def _add(uid, amount, reason):
    con.execute("UPDATE users SET balance=balance+? WHERE id=?", (amount, uid))
    con.execute("INSERT INTO ledger(user_id,amount,reason) VALUES(?,?,?)", (uid, amount, reason))


def ensure_user(uid, name, ref_by=None):
    with con:
        ref = ref_by if ref_by != uid and ref_by and one("SELECT 1 FROM users WHERE id=?", ref_by) else None
        cur = con.execute("INSERT OR IGNORE INTO users(id,name,ref_by) VALUES(?,?,?)", (uid, name, ref))
        gift = max(config.START_GIFT, config.ADMIN_GIFT if uid in config.ADMIN_IDS else 0)
        if cur.rowcount and gift:
            _add(uid, gift, "sovg'a")
        if not cur.rowcount:
            con.execute("UPDATE users SET name=? WHERE id=?", (name, uid))
    return one("SELECT * FROM users WHERE id=?", uid)


def credit(uid, amount, reason):
    """Admin qo'lda qo'shadi yoki ayiradi. Balans manfiy bo'lib qolsa False."""
    try:
        with con:
            if not one("SELECT 1 FROM users WHERE id=?", uid):
                return False
            _add(uid, amount, reason)
        return True
    except sqlite3.IntegrityError:
        return False


# --- to'lovlar ---
def new_payment(uid, amount):
    with con:
        con.execute("UPDATE payments SET status='cancelled' WHERE user_id=? AND status='waiting'", (uid,))
        return con.execute("INSERT INTO payments(user_id,amount) VALUES(?,?)", (uid, amount)).lastrowid


def attach_receipt(uid, file_uid):
    """Qaytaradi: (to'lov, shu chek avval yuborilganmi)."""
    with con:
        p = one("SELECT * FROM payments WHERE user_id=? AND status='waiting' ORDER BY id DESC", uid)
        if not p:
            return None, False
        dup = one("SELECT 1 FROM payments WHERE file_uid=?", file_uid) is not None
        con.execute("UPDATE payments SET status='review', file_uid=? WHERE id=?", (file_uid, p["id"]))
        return p, dup


def decide_payment(pid, approve):
    """Faqat bir marta ishlaydi. Qaytaradi: (to'lov, taklif bonusi (uid, summa) yoki None)."""
    with con:
        cur = con.execute("UPDATE payments SET status=? WHERE id=? AND status='review'",
                          ("approved" if approve else "rejected", pid))
        if not cur.rowcount:
            return None, None
        p = one("SELECT * FROM payments WHERE id=?", pid)
        ref = None
        if approve:
            _add(p["user_id"], p["amount"], f"to'lov #{pid}")
            n = one("SELECT COUNT(*) c FROM payments WHERE user_id=? AND status='approved'", p["user_id"])["c"]
            by = one("SELECT ref_by FROM users WHERE id=?", p["user_id"])["ref_by"]
            bonus = p["amount"] * config.REF_PERCENT // 100
            if n == 1 and by and bonus > 0:
                _add(by, bonus, f"taklif {p['user_id']}")
                ref = (by, bonus)
        return p, ref


# --- qoralama va ishlar ---
def drafts_today(uid):
    return one("SELECT COUNT(*) c FROM drafts WHERE user_id=? AND created>datetime('now','-1 day')", uid)["c"]


def new_draft(uid, kind, data):
    with con:
        return con.execute("INSERT INTO drafts(user_id,kind,data) VALUES(?,?,?)",
                           (uid, kind, json.dumps(data, ensure_ascii=False))).lastrowid


def get_draft(uid, did):
    return one("SELECT * FROM drafts WHERE id=? AND user_id=?", did, uid)


class Refused(Exception):
    """Foydalanuvchiga ko'rsatiladigan rad javobi."""


def start_job(uid, kind, title, data, price, draft_id=None):
    with con:
        n = one("SELECT COUNT(*) c FROM jobs WHERE user_id=? AND status IN('queued','running')", uid)["c"]
        if n >= config.MAX_ACTIVE_JOBS:
            raise Refused("Avvalgi buyurtmalaringiz tayyor bo'lishini kuting.")
        if draft_id and not con.execute("UPDATE drafts SET used=1 WHERE id=? AND used=0", (draft_id,)).rowcount:
            raise Refused("Bu ssenariy allaqachon yuborilgan.")
        if not con.execute("UPDATE users SET balance=balance-? WHERE id=? AND balance>=?", (price, uid, price)).rowcount:
            raise Refused("Balans yetarli emas. Avval hisobni to'ldiring.")
        jid = con.execute("INSERT INTO jobs(user_id,kind,title,data,draft_id,price) VALUES(?,?,?,?,?,?)",
                          (uid, kind, title, json.dumps(data, ensure_ascii=False), draft_id, price)).lastrowid
        con.execute("INSERT INTO ledger(user_id,amount,reason) VALUES(?,?,?)", (uid, -price, f"ish #{jid}"))
        return jid


def job(jid):
    return one("SELECT * FROM jobs WHERE id=?", jid)


def set_running(jid):
    with con:
        con.execute("UPDATE jobs SET status='running' WHERE id=? AND status='queued'", (jid,))


def finish_job(jid):
    with con:
        con.execute("UPDATE jobs SET status='done' WHERE id=? AND status='running'", (jid,))


def set_file(jid, file_id):
    with con:
        con.execute("UPDATE jobs SET file_id=? WHERE id=?", (file_id, jid))


def fail_job(jid):
    """Pulni bir martagina qaytaradi."""
    with con:
        if not con.execute("UPDATE jobs SET status='failed' WHERE id=? AND status IN('queued','running')", (jid,)).rowcount:
            return False
        j = job(jid)
        _add(j["user_id"], j["price"], f"qaytarildi #{jid}")
        if j["draft_id"]:
            con.execute("UPDATE drafts SET used=0 WHERE id=?", (j["draft_id"],))
        return True


def stats():
    q = lambda s: one(s)[0] or 0
    return {
        "users": q("SELECT COUNT(*) FROM users"),
        "today": q("SELECT COUNT(*) FROM users WHERE created>datetime('now','-1 day')"),
        "income": q("SELECT SUM(amount) FROM payments WHERE status='approved'"),
        "income30": q("SELECT SUM(amount) FROM payments WHERE status='approved' AND created>datetime('now','-30 day')"),
        "review": q("SELECT COUNT(*) FROM payments WHERE status='review'"),
        "done": q("SELECT COUNT(*) FROM jobs WHERE status='done'"),
        "failed": q("SELECT COUNT(*) FROM jobs WHERE status='failed'"),
        "owed": q("SELECT SUM(balance) FROM users"),
    }
