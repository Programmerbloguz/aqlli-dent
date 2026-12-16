"""Aqlli Dent — stomatologiya markazi sayti uchun server.

Faqat Python standart kutubxonasi: paket o'rnatish shart emas.
Ishga tushirish:  python server.py      ->  http://127.0.0.1:8775
Ma'lumotlar bazasi: data/klinika.db (SQLite)

Birinchi ishga tushishda admin va 4 ta shifokor akkaunti yaratiladi,
kirish ma'lumotlari data/admin_sozlama.json fayliga yoziladi.

AI: data/ai_kalit.txt fayliga (yoki GEMINI_API_KEY muhit o'zgaruvchisiga)
bepul Gemini API kalitini yozsangiz, AI yordamchi Gemini orqali ishlaydi.
Kalit bo'lmasa, o'rnatilgan qoidaviy tahlil ishlaydi.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
DATA = ROOT / "data"
DB_PATH = DATA / "klinika.db"
ADMIN_FILE = DATA / "admin_sozlama.json"
AI_KEY_FILE = DATA / "ai_kalit.txt"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8775"))
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
SESSION_DAYS = 14
MAX_BODY = 16 * 1024

SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 20) for m in (0, 30)]
STATUSES = ("yangi", "tasdiqlandi", "bajarildi", "bekor")

# (nom, tavsif, daqiqa, narx, yo'nalish). "umumiy" xizmatni istalgan shifokor bajaradi.
SERVICES = [
    ("Ko'rik va 3D-skan", "Raqamli skaner, AI-rentgen tahlili va davolash rejasi. Birinchi tashrif bepul.", 40, 0, "umumiy"),
    ("Professional gigiyena", "Ultratovush va Air Flow bilan tosh va dog'larni tozalash, ftorlash.", 60, 350000, "umumiy"),
    ("Kariyesni davolash", "Mikroskop ostida, og'riqsiz anesteziya bilan; fotopolimer plomba.", 60, 450000, "umumiy"),
    ("Kanal davolash", "Endodontiya mikroskop va apeks-lokator bilan, bitta tashrifda.", 90, 900000, "umumiy"),
    ("Implant o'rnatish", "Kompyuter shabloni bo'yicha implant, 10 yillik kafolat.", 90, 4500000, "implant"),
    ("Elaynerlar", "Breketsiz tekislash: shaffof kapalar, 3D-reja oldindan ko'rsatiladi.", 45, 12000000, "ortodont"),
    ("Tishlarni oqartirish", "Klinikada bir seansda 6-8 tonga oqartirish.", 75, 1800000, "estetik"),
    ("Vinirlar (1 tish)", "Keramik vinir; dizayn avval ekranda tasdiqlanadi.", 60, 2500000, "estetik"),
    ("Bolalar stomatologiyasi", "O'yin xonasi, yumshoq yondashuv, sut tishlarini davolash.", 40, 250000, "bolalar"),
]
SPECIALTIES = {
    "ortodont": "Ortodont, elaynerlar",
    "implant": "Implantolog, jarroh",
    "estetik": "Estetik stomatolog, vinirlar",
    "bolalar": "Bolalar stomatologi",
    "umumiy": "Terapevt stomatolog",
}
DOCTORS = [
    ("Dilnoza Karimova", "+998900000011", "ortodont", "11 yil tajriba. Elaynerlar bo'yicha sertifikatlangan mutaxassis.", "dilnoza"),
    ("Sardor Rahimov", "+998900000012", "implant", "14 yil tajriba. 3000 dan ortiq implant o'rnatgan.", "sardor"),
    ("Jasur Aliyev", "+998900000013", "estetik", "9 yil tajriba. Raqamli tabassum dizayni va vinirlar.", "jasur"),
    ("Malika Yusupova", "+998900000014", "bolalar", "8 yil tajriba. Bolalar bilan o'yin orqali ishlaydi.", "malika"),
]
DOW = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]

_lock = threading.Lock()
_login_fail = {}
_ai_hits = {}


# ---------------------------------------------------------------- baza
def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def hash_pw(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 200_000)
    return salt.hex() + "$" + digest.hex()


def check_pw(pw, stored):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
    except ValueError:
        return False
    other = hash_pw(pw, bytes.fromhex(salt_hex)).split("$", 1)[1]
    return hmac.compare_digest(other, digest_hex)


def add_column(c, table, column, ddl):
    if column not in [r[1] for r in c.execute(f"PRAGMA table_info({table})")]:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def init_db():
    DATA.mkdir(exist_ok=True)
    with connect() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users(
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE NOT NULL,
              pw TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'patient', created INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(
              token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
              expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS services(
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, info TEXT NOT NULL,
              minutes INTEGER NOT NULL, price INTEGER NOT NULL,
              active INTEGER NOT NULL DEFAULT 1, sort INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS appointments(
              id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id),
              name TEXT NOT NULL, phone TEXT NOT NULL,
              service_id INTEGER NOT NULL REFERENCES services(id),
              day TEXT NOT NULL, time TEXT NOT NULL, note TEXT DEFAULT '', teeth TEXT DEFAULT '',
              status TEXT NOT NULL DEFAULT 'yangi', created INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS ix_app_day ON appointments(day, time);
            """
        )
        add_column(c, "users", "specialty", "TEXT DEFAULT ''")
        add_column(c, "users", "bio", "TEXT DEFAULT ''")
        add_column(c, "users", "photo", "TEXT DEFAULT ''")
        add_column(c, "services", "specialty", "TEXT NOT NULL DEFAULT 'umumiy'")
        add_column(c, "appointments", "doctor_id", "INTEGER REFERENCES users(id)")
        add_column(c, "appointments", "diagnosis", "TEXT DEFAULT ''")
        add_column(c, "appointments", "plan", "TEXT DEFAULT ''")
        add_column(c, "appointments", "summary", "TEXT DEFAULT ''")
        add_column(c, "appointments", "ai_triage", "TEXT DEFAULT ''")

        if not c.execute("SELECT 1 FROM services").fetchone():
            c.executemany(
                "INSERT INTO services(name, info, minutes, price, specialty, sort) VALUES (?,?,?,?,?,?)",
                [(n, i, m, p, s, k) for k, (n, i, m, p, s) in enumerate(SERVICES)],
            )
        else:
            for n, _i, _m, _p, s in SERVICES:
                c.execute("UPDATE services SET specialty=? WHERE name=? AND specialty='umumiy'", (s, n))

        creds = json.loads(ADMIN_FILE.read_text(encoding="utf-8")) if ADMIN_FILE.exists() else {}
        changed = False
        if not c.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
            phone, pw = "+998900000000", secrets.token_urlsafe(9)
            c.execute(
                "INSERT INTO users(name, phone, pw, role, created) VALUES (?,?,?,?,?)",
                ("Administrator", phone, hash_pw(pw), "admin", int(time.time())),
            )
            creds.update({"telefon": phone, "parol": pw})
            changed = True
        if not c.execute("SELECT 1 FROM users WHERE role='doctor'").fetchone():
            creds["shifokorlar"] = []
            for name, phone, spec, bio, photo in DOCTORS:
                pw = secrets.token_urlsafe(9)
                c.execute(
                    "INSERT INTO users(name, phone, pw, role, specialty, bio, photo, created) VALUES (?,?,?,?,?,?,?,?)",
                    (name, phone, hash_pw(pw), "doctor", spec, bio, photo, int(time.time())),
                )
                creds["shifokorlar"].append({"ism": name, "telefon": phone, "parol": pw})
            changed = True
        if changed:
            creds["izoh"] = "Admin va shifokorlar uchun kirish ma'lumotlari. Bu faylni hech kimga yubormang va GitHub'ga yuklamang."
            ADMIN_FILE.write_text(json.dumps(creds, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Akkauntlar yaratildi. Kirish ma'lumotlari: {ADMIN_FILE}")


# ---------------------------------------------------------------- yordamchi
def norm_phone(raw):
    digits = re.sub(r"\D", "", str(raw or ""))
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) != 12 or not digits.startswith("998"):
        return None
    return "+" + digits


def clean(text, limit):
    return str(text or "").strip()[:limit]


def user_public(row):
    return {"id": row["id"], "name": row["name"], "phone": row["phone"], "role": row["role"]}


def doctor_public(row):
    return {
        "id": row["id"], "name": row["name"], "specialty": row["specialty"],
        "specialty_name": SPECIALTIES.get(row["specialty"], ""), "bio": row["bio"], "photo": row["photo"],
    }


def appointment_rows(c, where="", args=()):
    sql = (
        "SELECT a.*, s.name AS service, s.price AS price, d.name AS doctor FROM appointments a "
        "JOIN services s ON s.id = a.service_id LEFT JOIN users d ON d.id = a.doctor_id "
        + where + " ORDER BY a.day, a.time"
    )
    return [dict(r) for r in c.execute(sql, args).fetchall()]


def candidates(c, service_id, doctor_id=None):
    """Shu xizmatni bajara oladigan shifokorlar."""
    if doctor_id:
        rows = c.execute("SELECT id FROM users WHERE id=? AND role='doctor'", (doctor_id,)).fetchall()
        return [r["id"] for r in rows]
    svc = c.execute("SELECT specialty FROM services WHERE id=?", (service_id,)).fetchone()
    spec = svc["specialty"] if svc else "umumiy"
    if spec == "umumiy":
        rows = c.execute("SELECT id FROM users WHERE role='doctor' ORDER BY id").fetchall()
    else:
        rows = c.execute("SELECT id FROM users WHERE role='doctor' AND specialty=? ORDER BY id", (spec,)).fetchall()
    return [r["id"] for r in rows]


def busy_doctors(c, day, slot):
    rows = c.execute(
        "SELECT doctor_id FROM appointments WHERE day=? AND time=? AND status!='bekor'", (day, slot)
    ).fetchall()
    return {r["doctor_id"] for r in rows}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------------------------------------------------------------- AI
def ai_key():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key and AI_KEY_FILE.exists():
        key = AI_KEY_FILE.read_text(encoding="utf-8").strip()
    return key


def gemini(prompt, schema):
    key = ai_key()
    if not key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json", "responseSchema": schema},
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode("utf-8"))
        return json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as e:
        print("Gemini xatosi, qoidaviy tahlilga o'tildi:", e)
        return None


TRIAGE_RULES = [
    # (kalit so'zlar, xizmat nomi, shoshilinchlik, xulosa, maslahatlar)
    (("shish", "yiring", "isitma", "harorat", "yuzim"), "Kanal davolash", "shoshilinch",
     "Shish va isitma yallig'lanish (abssess) belgisi bo'lishi mumkin.",
     ["Bugun yoki ertaga albatta ko'rining", "Yuzga tashqaridan sovuq bosing, issiq qo'ymang", "Antibiotikni o'zingiz boshlamang"]),
    (("tun", "kechasi", "uxlay olmay", "urib", "tepib", "chidab bo'lmas", "zirqirab"), "Kanal davolash", "shoshilinch",
     "Kuchli va o'z-o'zidan boshlanadigan og'riq ko'pincha tish nervi (pulpit) yallig'langanini bildiradi.",
     ["Imkon qadar tezroq ko'rining", "Og'riq qoldiruvchini qutidagi yo'riqnoma bo'yicha ichish mumkin", "Tishga aspirin yoki spirt qo'ymang"]),
    (("sindi", "siniq", "singan", "urildi", "zarba", "tushib ketdi", "qimirlayapti"), "Ko'rik va 3D-skan", "shoshilinch",
     "Tish shikastlangan. Tez yordam berilsa, tishni saqlab qolish imkoni yuqori.",
     ["Tushgan tishni sut yoki sho'r suvda olib keling", "Ildizini ushlamang va yuvmang", "1-2 soat ichida keling"]),
    (("aql tish",), "Implant o'rnatish", "tez orada",
     "Aql tishi muammosi: uni olib tashlash kerakligini rentgen hal qiladi.",
     ["Shu hafta ko'rining", "Iliq sho'r suv bilan chayqang", "Og'iz ochilmay qolsa, kechiktirmang"]),
    (("sovuq", "issiq", "shirin", "sezuvchan", "qimirla", "qora", "teshik", "dog'"), "Kariyesni davolash", "tez orada",
     "Sovuq yoki shirinlikdan og'rish ko'pincha kariyes yoki emal yupqalashganini bildiradi.",
     ["1-2 hafta ichida ko'rining", "Sezgir tishlar uchun pasta ishlating", "Juda sovuq va shirin narsalarni kamaytiring"]),
    (("milk", "qon", "qonay", "hid", "tosh"), "Professional gigiyena", "rejali",
     "Milk qonashi va hid ko'pincha tish toshi va milk yallig'lanishi (gingivit) belgisi.",
     ["Professional tozalash yordam beradi", "Ip (floss) bilan kuniga bir marta tozalang", "Yumshoq cho'tka ishlating"]),
    (("qiyshiq", "egri", "tekis", "breket", "elayner", "tishlam"), "Elaynerlar", "rejali",
     "Tishlarni tekislash uchun ortodont 3D-skan asosida reja tuzadi.",
     ["Bepul ko'rikda natija 3D-da ko'rsatiladi", "Elaynerlar 6-18 oy davom etadi"]),
    (("sariq", "oqart", "rang", "qoraygan"), "Tishlarni oqartirish", "rejali",
     "Rang o'zgarishi uchun oqartirish yoki vinir mos kelishi mumkin.",
     ["Avval gigiyena, keyin oqartirish tavsiya qilinadi", "Choy, qahva va sigaret rangga ta'sir qiladi"]),
    (("yo'q tish", "tishim yo'q", "olib tashlangan", "protez", "implant"), "Implant o'rnatish", "rejali",
     "Yo'qolgan tish o'rnini implant bilan tiklash mumkin.",
     ["Kompyuter tomografiyasi bilan suyak hajmi tekshiriladi", "10 yillik kafolat beriladi"]),
    (("bola", "farzand", "o'g'l", "qiz", "sut tish"), "Bolalar stomatologiyasi", "tez orada",
     "Bolalar tishlari tez yemiriladi, erta ko'rik muhim.",
     ["Birinchi tashrif o'yin tarzida o'tadi", "Kechasi shirin ichimlik bermang"]),
]


def local_triage(text):
    t = text.lower().replace("ʻ", "'").replace("‘", "'").replace("’", "'")
    order = {"shoshilinch": 0, "tez orada": 1, "rejali": 2}
    hits = [r for r in TRIAGE_RULES if any(k in t for k in r[0])]
    if not hits:
        return {
            "service": "Ko'rik va 3D-skan", "urgency": "rejali",
            "summary": "Aniq sababni 3D-skan va shifokor ko'rigi ko'rsatadi.",
            "advice": ["Bepul ko'rikka yoziling", "Kuniga 2 marta 2 daqiqa tish yuving"],
        }
    hits.sort(key=lambda r: order[r[2]])
    best = hits[0]
    child = next((r for r in hits if r[1] == "Bolalar stomatologiyasi"), None)
    if child and best[2] != "shoshilinch":
        # Bolada har qanday muammoni bolalar shifokori ko'radi
        best = (best[0], child[1], best[2], best[3] + " " + child[3], best[4])
    advice = list(best[4])
    for extra in hits[1:2]:
        advice += [a for a in extra[4][:1] if a not in advice]
    return {"service": best[1], "urgency": best[2], "summary": best[3], "advice": advice[:4]}


def triage(c, text, teeth):
    services = [dict(r) for r in c.execute("SELECT id, name, specialty FROM services WHERE active=1")]
    names = [s["name"] for s in services]
    result, source = None, "local"
    prompt = (
        "Sen stomatologiya klinikasining yordamchisisan. Bemor o'zbek tilida shikoyat yozdi. "
        "Tashxis qo'yma, faqat qaysi xizmat va qanchalik tez kelish kerakligini taxmin qil. "
        "Javobni faqat o'zbek tilida (lotin yozuvi) ber. Xizmat nomi quyidagilardan biri bo'lsin: "
        + "; ".join(names)
        + f". Shoshilinchlik: shoshilinch, tez orada yoki rejali. Tanlangan tishlar (FDI): {teeth or 'yoq'}. "
        f"Shikoyat: {text}"
    )
    schema = {
        "type": "OBJECT",
        "properties": {
            "service": {"type": "STRING"},
            "urgency": {"type": "STRING", "enum": ["shoshilinch", "tez orada", "rejali"]},
            "summary": {"type": "STRING"},
            "advice": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["service", "urgency", "summary", "advice"],
    }
    g = gemini(prompt, schema)
    if g and g.get("service") in names and g.get("urgency") in ("shoshilinch", "tez orada", "rejali"):
        result, source = g, "gemini"
    if not result:
        result = local_triage(text)
    svc = next((s for s in services if s["name"] == result["service"]), services[0])
    spec = svc["specialty"]
    doc = None
    if spec != "umumiy":
        row = c.execute("SELECT * FROM users WHERE role='doctor' AND specialty=? LIMIT 1", (spec,)).fetchone()
        doc = doctor_public(row) if row else None
    return {
        "service_id": svc["id"], "service": svc["name"], "urgency": result["urgency"],
        "summary": clean(result["summary"], 400), "advice": [clean(a, 160) for a in result["advice"][:4]],
        "doctor": doc, "source": source,
    }


def patient_summary(diagnosis, plan, service):
    prompt = (
        "Sen stomatolog yordamchisisan. Shifokor yozgan tibbiy xulosani bemor tushunadigan oddiy o'zbek tilida "
        "(lotin yozuvi) 3-4 gapda qayta yoz. Qo'rqitma, aniq bo'l, oxirida keyingi qadamni ayt. "
        f"Xizmat: {service}. Tashxis: {diagnosis}. Reja: {plan}"
    )
    g = gemini(prompt, {"type": "OBJECT", "properties": {"text": {"type": "STRING"}}, "required": ["text"]})
    if g and g.get("text"):
        return clean(g["text"], 1200), "gemini"
    parts = [f"Bugun sizga \"{service}\" xizmati ko'rsatildi."]
    if diagnosis:
        parts.append(f"Shifokor xulosasi: {diagnosis.rstrip('.')}.")
    if plan:
        parts.append(f"Keyingi reja: {plan.rstrip('.')}.")
    parts.append("Savol tug'ilsa, klinikaga qo'ng'iroq qiling yoki kabinetdan yangi qabulga yoziling.")
    return " ".join(parts), "local"


# ---------------------------------------------------------------- server
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".mp4": "video/mp4",
    ".json": "application/json; charset=utf-8",
}
PRETTY = {
    "/": "index.html", "/kirish": "kirish.html", "/kabinet": "kabinet.html",
    "/admin": "admin.html", "/shifokor": "shifokor.html", "/yoriqnoma": "yoriqnoma.html",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "AqlliDent/2.0"

    def send_json(self, status, payload, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra_headers or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if "/api/" in (str(args[0]) if args else ""):
            super().log_message(fmt, *args)

    def serve_static(self, path):
        rel = PRETTY.get(path, path.lstrip("/"))
        target = (PUBLIC / rel).resolve()
        if not target.is_relative_to(PUBLIC) or not target.is_file():
            self.send_error(404, "Topilmadi")
            return
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if target.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".mp4"):
            self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    def session_user(self, c):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        token = jar["sid"].value if "sid" in jar else None
        if not token:
            return None, None
        row = c.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token=? AND s.expires>?",
            (token, int(time.time())),
        ).fetchone()
        return row, token

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ApiError(413, "So'rov juda katta")
        if not length:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "Noto'g'ri ma'lumot formati")
        if not isinstance(data, dict):
            raise ApiError(400, "Noto'g'ri ma'lumot formati")
        return data

    def do_GET(self):
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            self.handle_api("GET", url)
        else:
            self.serve_static(url.path)

    def do_POST(self):
        url = urlparse(self.path)
        if url.path.startswith("/api/"):
            self.handle_api("POST", url)
        else:
            self.send_error(405)

    def handle_api(self, method, url):
        try:
            body = self.read_body() if method == "POST" else {}
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            with _lock, connect() as c:
                user, token = self.session_user(c)
                result = self.route(c, method, url.path[4:], user, token, body, query)
            status, payload, headers = result if len(result) == 3 else (*result, None)
            self.send_json(status, payload, headers)
        except ApiError as e:
            self.send_json(e.status, {"error": e.message})
        except Exception as e:  # noqa: BLE001
            self.log_error("Xatolik: %r", e)
            self.send_json(500, {"error": "Serverda xatolik. Birozdan keyin qayta urinib ko'ring."})

    # -- marshrutlar
    def route(self, c, method, path, user, token, body, q):
        def need_role(*roles):
            if not user:
                raise ApiError(401, "Avval kabinetingizga kiring")
            if user["role"] not in roles:
                raise ApiError(403, "Bu bo'limga kirish huquqingiz yo'q")

        if method == "GET" and path == "/me":
            return 200, {"user": user_public(user) if user else None}

        if method == "GET" and path == "/services":
            rows = c.execute("SELECT * FROM services WHERE active=1 ORDER BY sort, id").fetchall()
            return 200, {"services": [dict(r) for r in rows]}

        if method == "GET" and path == "/doctors":
            rows = c.execute("SELECT * FROM users WHERE role='doctor' ORDER BY id").fetchall()
            return 200, {"doctors": [doctor_public(r) for r in rows]}

        if method == "GET" and path == "/slots":
            day = q.get("day", "")
            try:
                service_id = int(q.get("service_id") or 0)
                doctor_id = int(q.get("doctor_id") or 0) or None
            except ValueError:
                raise ApiError(400, "Noto'g'ri so'rov")
            cands = set(candidates(c, service_id, doctor_id))
            taken = [s for s in SLOTS if not (cands - busy_doctors(c, day, s))]
            return 200, {"slots": SLOTS, "taken": taken}

        if method == "POST" and path == "/ai/triage":
            ip = self.client_address[0]
            hits = [t for t in _ai_hits.get(ip, []) if t > time.time() - 600]
            if len(hits) >= 20:
                raise ApiError(429, "AI yordamchiga juda ko'p so'rov yuborildi. 10 daqiqadan keyin urinib ko'ring")
            _ai_hits[ip] = hits + [time.time()]
            text = clean(body.get("text"), 600)
            if len(text) < 3:
                raise ApiError(400, "Nima bezovta qilayotganini bir-ikki gap bilan yozing")
            return 200, triage(c, text, clean(body.get("teeth"), 120))

        if method == "POST" and path == "/register":
            name = clean(body.get("name"), 80)
            phone = norm_phone(body.get("phone"))
            pw = str(body.get("password") or "")
            if len(name) < 2:
                raise ApiError(400, "Ismingizni yozing")
            if not phone:
                raise ApiError(400, "Telefon raqam +998 XX XXX XX XX ko'rinishida bo'lsin")
            if len(pw) < 6:
                raise ApiError(400, "Parol kamida 6 belgidan iborat bo'lsin")
            if c.execute("SELECT 1 FROM users WHERE phone=?", (phone,)).fetchone():
                raise ApiError(409, "Bu raqam bilan akkaunt bor. Kirish bo'limidan kiring")
            cur = c.execute(
                "INSERT INTO users(name, phone, pw, created) VALUES (?,?,?,?)",
                (name, phone, hash_pw(pw), int(time.time())),
            )
            c.execute("UPDATE appointments SET user_id=? WHERE phone=? AND user_id IS NULL", (cur.lastrowid, phone))
            row = c.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
            return self.start_session(c, row)

        if method == "POST" and path == "/login":
            ip = self.client_address[0]
            fails = [t for t in _login_fail.get(ip, []) if t > time.time() - 600]
            if len(fails) >= 8:
                raise ApiError(429, "Juda ko'p urinish. 10 daqiqadan keyin qayta urinib ko'ring")
            phone = norm_phone(body.get("phone"))
            row = c.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone() if phone else None
            if not row or not check_pw(str(body.get("password") or ""), row["pw"]):
                fails.append(time.time())
                _login_fail[ip] = fails
                raise ApiError(401, "Telefon raqam yoki parol noto'g'ri")
            _login_fail.pop(ip, None)
            return self.start_session(c, row)

        if method == "POST" and path == "/logout":
            if token:
                c.execute("DELETE FROM sessions WHERE token=?", (token,))
            return 200, {"ok": True}, [("Set-Cookie", "sid=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")]

        if method == "POST" and path == "/appointments":
            return self.create_appointment(c, user, body)

        if method == "GET" and path == "/my/appointments":
            need_role("patient", "admin", "doctor")
            return 200, {"appointments": appointment_rows(c, "WHERE a.user_id=?", (user["id"],))}

        m = re.fullmatch(r"/my/appointments/(\d+)/cancel", path)
        if method == "POST" and m:
            need_role("patient", "admin", "doctor")
            row = c.execute("SELECT * FROM appointments WHERE id=? AND user_id=?", (m[1], user["id"])).fetchone()
            if not row:
                raise ApiError(404, "Qabul topilmadi")
            if row["status"] in ("bajarildi", "bekor"):
                raise ApiError(400, "Bu qabulni bekor qilib bo'lmaydi")
            c.execute("UPDATE appointments SET status='bekor' WHERE id=?", (row["id"],))
            return 200, {"ok": True}

        if path.startswith("/doctor/"):
            need_role("doctor")
            return self.doctor_route(c, method, path[7:], user, body, q)

        if path.startswith("/admin/"):
            need_role("admin")
            return self.admin_route(c, method, path[6:], body, q)

        raise ApiError(404, "Bunday manzil yo'q")

    def start_session(self, c, row):
        token = secrets.token_urlsafe(32)
        exp = int(time.time()) + SESSION_DAYS * 86400
        c.execute("DELETE FROM sessions WHERE expires<?", (int(time.time()),))
        c.execute("INSERT INTO sessions(token, user_id, expires) VALUES (?,?,?)", (token, row["id"], exp))
        cookie = f"sid={token}; Path=/; Max-Age={SESSION_DAYS * 86400}; HttpOnly; SameSite=Lax"
        return 200, {"user": user_public(row)}, [("Set-Cookie", cookie)]

    def create_appointment(self, c, user, body):
        name = clean(body.get("name") or (user["name"] if user else ""), 80)
        phone = norm_phone(body.get("phone") or (user["phone"] if user else ""))
        day = clean(body.get("day"), 10)
        slot = clean(body.get("time"), 5)
        note = clean(body.get("note"), 500)
        teeth = clean(body.get("teeth"), 200)
        ai_note = clean(body.get("ai_triage"), 600)
        try:
            service_id = int(body.get("service_id"))
            doctor_id = int(body.get("doctor_id") or 0) or None
        except (TypeError, ValueError):
            raise ApiError(400, "Xizmatni tanlang")
        if len(name) < 2:
            raise ApiError(400, "Ismingizni yozing")
        if not phone:
            raise ApiError(400, "Telefon raqam +998 XX XXX XX XX ko'rinishida bo'lsin")
        try:
            d = date.fromisoformat(day)
        except ValueError:
            raise ApiError(400, "Sanani tanlang")
        if d < date.today() or d > date.today() + timedelta(days=60):
            raise ApiError(400, "Bugundan boshlab 60 kun ichidagi sanani tanlang")
        if slot not in SLOTS:
            raise ApiError(400, "Vaqtni tanlang")
        if d == date.today() and slot <= datetime.now().strftime("%H:%M"):
            raise ApiError(400, "Bu vaqt o'tib ketdi, keyingisini tanlang")
        if not c.execute("SELECT 1 FROM services WHERE id=? AND active=1", (service_id,)).fetchone():
            raise ApiError(400, "Xizmatni tanlang")
        free = [x for x in candidates(c, service_id, doctor_id) if x not in busy_doctors(c, day, slot)]
        if not free:
            raise ApiError(409, "Bu vaqt hozirgina band bo'ldi. Boshqa vaqtni tanlang")
        cur = c.execute(
            "INSERT INTO appointments(user_id, name, phone, service_id, doctor_id, day, time, note, teeth, ai_triage, created)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (user["id"] if user and user["role"] == "patient" else None, name, phone, service_id, free[0],
             day, slot, note, teeth, ai_note, int(time.time())),
        )
        row = appointment_rows(c, "WHERE a.id=?", (cur.lastrowid,))[0]
        row["weekday"] = DOW[d.weekday()]
        return 201, {"appointment": row}

    def doctor_route(self, c, method, path, user, body, q):
        if method == "GET" and path == "/appointments":
            day = q.get("day") or date.today().isoformat()
            rows = appointment_rows(c, "WHERE a.doctor_id=? AND a.day=? AND a.status!='bekor'", (user["id"], day))
            week = appointment_rows(
                c, "WHERE a.doctor_id=? AND a.day>=? AND a.day<=? AND a.status!='bekor'",
                (user["id"], date.today().isoformat(), (date.today() + timedelta(days=6)).isoformat()),
            )
            me = c.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            return 200, {"appointments": rows, "week": week, "doctor": doctor_public(me)}

        m = re.fullmatch(r"/appointments/(\d+)", path)
        if method == "POST" and m:
            row = c.execute("SELECT * FROM appointments WHERE id=? AND doctor_id=?", (m[1], user["id"])).fetchone()
            if not row:
                raise ApiError(404, "Qabul topilmadi")
            status = body.get("status", row["status"])
            if status not in STATUSES:
                raise ApiError(400, "Holat noto'g'ri")
            c.execute(
                "UPDATE appointments SET status=?, diagnosis=?, plan=?, summary=? WHERE id=?",
                (status, clean(body.get("diagnosis", row["diagnosis"]), 800), clean(body.get("plan", row["plan"]), 800),
                 clean(body.get("summary", row["summary"]), 1200), row["id"]),
            )
            return 200, {"ok": True}

        if method == "POST" and path == "/ai/summary":
            text, source = patient_summary(
                clean(body.get("diagnosis"), 800), clean(body.get("plan"), 800), clean(body.get("service"), 80)
            )
            return 200, {"text": text, "source": source}

        raise ApiError(404, "Bunday manzil yo'q")

    def admin_route(self, c, method, path, body, q):
        one = lambda sql, *a: c.execute(sql, a).fetchone()[0]  # noqa: E731
        if method == "GET" and path == "/stats":
            today = date.today().isoformat()
            return 200, {
                "today": one("SELECT COUNT(*) FROM appointments WHERE day=? AND status!='bekor'", today),
                "new": one("SELECT COUNT(*) FROM appointments WHERE status='yangi'"),
                "patients": one("SELECT COUNT(*) FROM users WHERE role='patient'"),
                "revenue": one(
                    "SELECT COALESCE(SUM(s.price),0) FROM appointments a JOIN services s ON s.id=a.service_id"
                    " WHERE a.day LIKE ? AND a.status IN ('tasdiqlandi','bajarildi')",
                    today[:7] + "%",
                ),
                "ai": one("SELECT COUNT(*) FROM appointments WHERE ai_triage!=''"),
                "week": [
                    {
                        "day": (date.today() + timedelta(days=i)).isoformat(),
                        "count": one(
                            "SELECT COUNT(*) FROM appointments WHERE day=? AND status!='bekor'",
                            (date.today() + timedelta(days=i)).isoformat(),
                        ),
                    }
                    for i in range(7)
                ],
                "doctors": [
                    {"name": r["name"], "count": r["n"]}
                    for r in c.execute(
                        "SELECT u.name, COUNT(a.id) n FROM users u LEFT JOIN appointments a ON a.doctor_id=u.id"
                        " AND a.day>=? AND a.status!='bekor' WHERE u.role='doctor' GROUP BY u.id ORDER BY u.id",
                        (today,),
                    )
                ],
            }

        if method == "GET" and path == "/appointments":
            where, args = [], []
            if q.get("status") in STATUSES:
                where.append("a.status=?")
                args.append(q["status"])
            if q.get("day"):
                where.append("a.day=?")
                args.append(q["day"])
            if q.get("doctor_id"):
                where.append("a.doctor_id=?")
                args.append(q["doctor_id"])
            if q.get("q"):
                where.append("(a.name LIKE ? OR a.phone LIKE ?)")
                args += [f"%{q['q']}%"] * 2
            sql_where = ("WHERE " + " AND ".join(where)) if where else ""
            return 200, {"appointments": appointment_rows(c, sql_where, tuple(args))}

        m = re.fullmatch(r"/appointments/(\d+)", path)
        if method == "POST" and m:
            row = c.execute("SELECT * FROM appointments WHERE id=?", (m[1],)).fetchone()
            if not row:
                raise ApiError(404, "Qabul topilmadi")
            status = body.get("status", row["status"])
            if status not in STATUSES:
                raise ApiError(400, "Holat noto'g'ri")
            doctor_id = body.get("doctor_id", row["doctor_id"])
            if doctor_id:
                doctor_id = int(doctor_id)
                if not c.execute("SELECT 1 FROM users WHERE id=? AND role='doctor'", (doctor_id,)).fetchone():
                    raise ApiError(400, "Shifokor topilmadi")
                if doctor_id != row["doctor_id"] and doctor_id in busy_doctors(c, row["day"], row["time"]):
                    raise ApiError(409, "Bu shifokor shu vaqtda band")
            c.execute("UPDATE appointments SET status=?, doctor_id=? WHERE id=?", (status, doctor_id or None, row["id"]))
            return 200, {"ok": True}

        if method == "GET" and path == "/patients":
            rows = c.execute(
                "SELECT u.id, u.name, u.phone, u.created, COUNT(a.id) AS visits, MAX(a.day) AS last_day"
                " FROM users u LEFT JOIN appointments a ON a.user_id=u.id"
                " WHERE u.role='patient' GROUP BY u.id ORDER BY u.created DESC"
            ).fetchall()
            return 200, {"patients": [dict(r) for r in rows]}

        if method == "GET" and path == "/doctors":
            rows = c.execute("SELECT * FROM users WHERE role='doctor' ORDER BY id").fetchall()
            out = []
            for r in rows:
                d = doctor_public(r)
                d["phone"] = r["phone"]
                out.append(d)
            return 200, {"doctors": out, "specialties": SPECIALTIES}

        if method == "POST" and path == "/doctors":
            name = clean(body.get("name"), 80)
            phone = norm_phone(body.get("phone"))
            pw = str(body.get("password") or "")
            spec = body.get("specialty")
            if len(name) < 2 or not phone or len(pw) < 6 or spec not in SPECIALTIES:
                raise ApiError(400, "Ism, telefon, kamida 6 belgili parol va yo'nalishni to'ldiring")
            if c.execute("SELECT 1 FROM users WHERE phone=?", (phone,)).fetchone():
                raise ApiError(409, "Bu raqam bilan akkaunt bor")
            c.execute(
                "INSERT INTO users(name, phone, pw, role, specialty, bio, created) VALUES (?,?,?,?,?,?,?)",
                (name, phone, hash_pw(pw), "doctor", spec, clean(body.get("bio"), 200), int(time.time())),
            )
            return 200, {"ok": True}

        if method == "GET" and path == "/services":
            rows = c.execute("SELECT * FROM services ORDER BY sort, id").fetchall()
            return 200, {"services": [dict(r) for r in rows], "specialties": SPECIALTIES}

        m = re.fullmatch(r"/services/(\d+)", path)
        if method == "POST" and (m or path == "/services"):
            name = clean(body.get("name"), 80)
            info = clean(body.get("info"), 300)
            spec = body.get("specialty") if body.get("specialty") in SPECIALTIES else "umumiy"
            try:
                price = max(0, int(body.get("price")))
                minutes = max(10, int(body.get("minutes")))
            except (TypeError, ValueError):
                raise ApiError(400, "Narx va davomiylik son bo'lsin")
            active = 1 if body.get("active", True) else 0
            if len(name) < 2:
                raise ApiError(400, "Xizmat nomini yozing")
            if m:
                c.execute(
                    "UPDATE services SET name=?, info=?, price=?, minutes=?, active=?, specialty=? WHERE id=?",
                    (name, info, price, minutes, active, spec, m[1]),
                )
            else:
                c.execute(
                    "INSERT INTO services(name, info, price, minutes, active, specialty, sort) VALUES (?,?,?,?,?,?,999)",
                    (name, info, price, minutes, active, spec),
                )
            return 200, {"ok": True}

        raise ApiError(404, "Bunday manzil yo'q")


def main():
    init_db()
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Aqlli Dent ishga tushdi: http://{HOST}:{PORT}")
    print("AI rejimi:", "Gemini" if ai_key() else "o'rnatilgan qoidaviy tahlil (data/ai_kalit.txt ga kalit yozing)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
