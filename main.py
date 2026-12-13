"""Scheme Mitra backend (FastAPI).  Start with:  python run.py"""
import os, re, json, hmac, hashlib, secrets, sqlite3, threading, time
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE = Path(__file__).parent


def load_env():
    p = BASE / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8-sig").splitlines():   # utf-8-sig: Windows Notepad adds a BOM
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        v = v.strip().strip('"').strip("'")
        if v and not os.environ.get(k.strip()):
            os.environ[k.strip()] = v


load_env()
try:                                     # optional: server-side voice for languages your device has no voice for
    from gtts import gTTS
except Exception:                        # noqa: BLE001
    gTTS = None
from data import QUESTIONS, SCHEMES, DOCS, UI   # noqa: E402
import ai                                        # noqa: E402

app = FastAPI(title="Scheme Mitra")
DEMO_OTP = os.getenv("DEMO_OTP", "1") == "1"      # shows the OTP on screen; set DEMO_OTP=0 when a real SMS gateway is used
LIMITS = {"age": (1, 120), "income": (0, 10**9)}
QMAP = {q["key"]: q for q in QUESTIONS}


# ---------- rules engine (deterministic: the AI never decides eligibility) ----------
def check(rule, profile):
    """True / False / None (unknown). A rule like {"any": [r1, r2]} is true if any alternative is true."""
    if "any" in rule:
        rs = [check(r, profile) for r in rule["any"]]
        return True if True in rs else (None if None in rs else False)
    v = profile.get(rule["f"])
    if v is None or v == "skip":
        return None
    try:
        if rule["op"] == "eq": return v == rule["v"]
        if rule["op"] == "in": return v in rule["v"]
        if rule["op"] == "lte": return float(v) <= rule["v"]
        if rule["op"] == "gte": return float(v) >= rule["v"]
    except (TypeError, ValueError):
        return None
    return None


def evaluate(scheme, profile):
    res = [check(r, profile) for r in scheme["rules"]]
    if False in res: return "no"
    return "maybe" if None in res else "yes"


def clean_profile(p):
    """Never trust a profile sent by the browser: keep only known fields with valid values."""
    out = {}
    if not isinstance(p, dict):
        return out
    for k, v in p.items():
        q = QMAP.get(k)
        if not q:
            continue
        if isinstance(v, str) and v == "skip":
            out[k] = "skip"
        elif q["type"] == "number":
            if isinstance(v, bool): continue
            try: n = float(v)
            except (TypeError, ValueError): continue
            lo, hi = LIMITS[k]
            if lo <= n <= hi: out[k] = int(n)
        elif isinstance(v, str) and v in [o[0] for o in q["options"]]:
            out[k] = v
    return out


def match(lang, profile):
    lang = lang if lang in UI else "en"
    results = []
    for s in SCHEMES:
        status = evaluate(s, profile)
        if status != "no":
            results.append({"id": s["id"], "status": status, "name": s["name"][lang], "benefit": s["benefit"][lang],
                            "who": s["who"][lang], "link": s["link"], "docs": [DOCS[d][lang] for d in s["docs"]]})
    return sorted(results, key=lambda r: r["status"] != "yes")


def next_step(lang, profile):
    lang = lang if lang in UI else "en"
    for i, q in enumerate(QUESTIONS):
        if q["key"] not in profile:
            return {"done": False, "step": i + 1, "total": len(QUESTIONS), "question": {
                "key": q["key"], "type": q["type"], "text": q["text"][lang],
                "options": [{"value": v, "label": l[lang], "aliases": sorted(set(l.values()) | {v})}
                            for v, l in q.get("options", [])]}}
    return {"done": True, "results": match(lang, profile)}


# ---------- API ----------
class Req(BaseModel):
    lang: str = "en"
    profile: dict = {}


class ChatReq(BaseModel):
    lang: str = "en"
    message: str = Field(min_length=1, max_length=1000)
    profile: dict = {}
    history: list = []


@app.post("/api/next")
def api_next(req: Req):
    return next_step(req.lang, clean_profile(req.profile))


@app.get("/api/ui/{lang}")
def api_ui(lang: str):
    return UI.get(lang, UI["en"])


@app.get("/api/config")
def config():
    return {"ai": ai.client is not None, "demo_otp": DEMO_OTP, "tts": gTTS is not None}


@app.get("/api/health")
def health():
    return {"ok": True, "ai": ai.client is not None, "schemes": len(SCHEMES), "languages": sorted(UI)}


@app.post("/api/chat")
def api_chat(b: ChatReq):
    if not ai.client:
        raise HTTPException(503, "AI not configured")
    msg = b.message.strip()
    if not msg:
        raise HTTPException(400, "Empty message")
    try:
        reply, profile, results = ai.chat(msg, b.lang, clean_profile(b.profile), b.history, lambda p: match(b.lang, p))
    except Exception as e:                      # key problems, no internet, quota ... see the terminal
        print(f"[AI ERROR] {type(e).__name__}: {e}")
        raise HTTPException(502, "AI service error")
    return {"reply": reply, "profile": clean_profile(profile), "results": results}


# ---------- read-aloud fallback (used when the browser has no voice for the language) ----------
TTS_LANGS = {"en": "en", "hi": "hi", "mr": "mr", "ta": "ta", "bn": "bn", "te": "te"}
_tts_cache = {}


@app.get("/api/tts")
def tts(lang: str = "en", text: str = ""):
    text = (text or "").strip()
    if gTTS is None:
        raise HTTPException(503, "Server voice not installed (pip install gTTS)")
    if lang not in TTS_LANGS or not text or len(text) > 400:
        raise HTTPException(400, "Bad request")
    audio = _tts_cache.get((lang, text))
    if audio is None:
        try:
            import io
            buf = io.BytesIO()
            gTTS(text=text, lang=TTS_LANGS[lang]).write_to_fp(buf)
            audio = buf.getvalue()
        except Exception as e:           # no internet, blocked, etc.
            print(f"[TTS ERROR] {type(e).__name__}: {e}")
            raise HTTPException(503, "Server voice unavailable")
        if len(_tts_cache) > 200:
            _tts_cache.clear()
        _tts_cache[(lang, text)] = audio
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "max-age=86400"})


# ---------- OTP login + saved profile ----------
DB_PATH = os.getenv("SM_DB") or str(BASE / "app.db")
_db = sqlite3.connect(DB_PATH, check_same_thread=False)
_db.execute("create table if not exists users(phone text primary key, profile text)")
_lock = threading.Lock()


def db_get(phone):
    with _lock:
        row = _db.execute("select profile from users where phone=?", (phone,)).fetchone()
    try:
        return clean_profile(json.loads(row[0])) if row else {}
    except ValueError:
        return {}


def db_put(phone, profile):
    with _lock:
        _db.execute("insert or replace into users values(?,?)", (phone, json.dumps(profile)))
        _db.commit()


def _secret():
    s = os.getenv("APP_SECRET", "").strip()
    if s and s != "change-me":
        return s.encode()
    f = BASE / ".secret"                         # random per-install secret, so tokens cannot be guessed
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip().encode()


SECRET = _secret()
TOKEN_TTL = 7 * 24 * 3600
OTPS = {}


def _sig(msg):
    return hmac.new(SECRET, msg.encode(), hashlib.sha256).hexdigest()[:32]


def make_token(phone):
    p = f"{phone}.{int(time.time()) + TOKEN_TTL}"
    return f"{p}.{_sig(p)}"


def who(auth):
    t = (auth or "").replace("Bearer ", "", 1).strip()
    try:
        phone, exp, sig = t.split(".")
        if (hmac.compare_digest(_sig(f"{phone}.{exp}").encode(), sig.encode())
                and int(exp) > time.time() and phone.isdigit()):
            return phone
    except (ValueError, UnicodeError):
        pass
    raise HTTPException(401, "Login required")


def norm_phone(p):
    d = re.sub(r"\D", "", p or "")
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    return d if len(d) == 10 else None


class Phone(BaseModel):
    phone: str


class Verify(BaseModel):
    phone: str
    otp: str


class ProfileIn(BaseModel):
    profile: dict = {}


@app.post("/api/auth/otp")
def send_otp(b: Phone):
    phone = norm_phone(b.phone)
    if not phone:
        raise HTTPException(400, "Invalid phone number")
    now, old = time.time(), OTPS.get(phone)
    if old and now - old["sent"] < 30:
        raise HTTPException(429, "Please wait before requesting another OTP")
    code = f"{secrets.randbelow(10**6):06d}"
    OTPS[phone] = {"code": code, "exp": now + 300, "sent": now, "tries": 0}
    print(f"[DEV] OTP for {phone}: {code}")        # replace with an SMS gateway (Twilio/MSG91) in production
    out = {"sent": True}
    if DEMO_OTP:
        out["demo_otp"] = code
    return out


@app.post("/api/auth/verify")
def verify(b: Verify):
    phone = norm_phone(b.phone)
    rec = OTPS.get(phone) if phone else None
    if not rec or rec["exp"] < time.time():
        OTPS.pop(phone, None)
        return {"token": None}
    rec["tries"] += 1
    if rec["tries"] > 5:
        OTPS.pop(phone, None)
        return {"token": None}
    if not hmac.compare_digest(rec["code"].encode(), (b.otp or "").strip().encode()):
        return {"token": None}
    OTPS.pop(phone, None)
    return {"token": make_token(phone), "profile": db_get(phone)}


@app.get("/api/profile")
def get_profile(authorization: str = Header(None)):
    return {"profile": db_get(who(authorization))}


@app.put("/api/profile")
def put_profile(b: ProfileIn, authorization: str = Header(None)):
    db_put(who(authorization), clean_profile(b.profile))
    return {"ok": True}


# ---------- app shell / PWA files ----------
FILES = {"manifest.json": "application/manifest+json", "sw.js": "text/javascript", "icon.svg": "image/svg+xml",
         "icon-192.png": "image/png", "icon-512.png": "image/png"}


def _serve(name, mt):
    return lambda: FileResponse(BASE / name, media_type=mt)


for _n, _m in FILES.items():
    app.add_api_route("/" + _n, _serve(_n, _m), methods=["GET"], include_in_schema=False)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE / "index.html", headers={"Cache-Control": "no-cache"})
