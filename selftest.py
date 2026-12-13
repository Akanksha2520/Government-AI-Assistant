"""Run:  python selftest.py   - checks rules, all 6 languages, login security, AI tool loop and app files."""
import os, sys, json, time, tempfile
os.environ["SM_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
import main, data, ai
from fastapi import HTTPException

n = 0
def ok(cond, msg):
    global n
    if not cond:
        print("FAIL:", msg); sys.exit(1)
    n += 1
def raises(code, fn):
    try: fn()
    except HTTPException as e: return e.status_code == code
    return False

LANGS = ["en", "hi", "mr", "ta", "bn", "te"]
# --- languages: every text exists and is translated
for l in LANGS:
    ok(set(data.UI[l]) == set(data.UI["en"]), f"UI keys differ for {l}")
    items = [q["text"] for q in data.QUESTIONS] + [o[1] for q in data.QUESTIONS for o in q.get("options", [])]
    items += list(data.DOCS.values()) + [s[k] for s in data.SCHEMES for k in ("name", "benefit", "who")]
    for t in items:
        ok(t[l].strip() and (l == "en" or t[l] != t["en"]), f"untranslated '{t['en']}' in {l}")
    ok(len(data.UI[l]["steps_list"]) == 4, f"steps {l}")
    q = main.next_step(l, {})["question"]; ok(q["text"] == data.QUESTIONS[0]["text"][l], f"question {l}")
# --- rules
P = {"age": 30, "gender": "female", "occupation": "farmer", "income": 120000, "category": "sc", "has_house": "no"}
r = {x["id"]: x["status"] for x in main.next_step("en", P)["results"]}
ok(r == {"pmkisan": "yes", "pmjay": "yes", "pmay": "yes", "apy": "yes", "pmuy": "yes"}, f"rules {r}")
r = {x["id"]: x["status"] for x in main.match("en", {**P, "income": "skip", "occupation": "student"})}
ok(r.get("nsp") == "maybe" and "pmkisan" not in r and r.get("apy") == "yes", f"skip rules {r}")
ok(main.next_step("en", {"age": 30})["step"] == 2, "next question")
# --- sanitising untrusted input
ok(main.clean_profile({"age": "abc", "income": -5, "gender": "x", "foo": 1, "category": "sc", "has_house": "skip"}) == {"category": "sc", "has_house": "skip"}, "clean_profile")
ok(main.clean_profile("junk") == {} and main.clean_profile({"age": True}) == {}, "clean_profile types")
ok(ai.clean({"age": 33.0, "gender": "alien", "skipped": ["income", "hack"], "income": 1e12}) == {"age": 33, "income": "skip"}, "ai.clean")
# --- OTP login and tokens
ph = "98765 43210"; code = main.send_otp(main.Phone(phone=ph))["demo_otp"] if main.DEMO_OTP else main.OTPS["9876543210"]["code"]
ok(raises(429, lambda: main.send_otp(main.Phone(phone=ph))), "otp rate limit")
ok(raises(400, lambda: main.send_otp(main.Phone(phone="123"))), "bad phone")
ok(main.verify(main.Verify(phone=ph, otp="000000"))["token"] is None or code == "000000", "wrong otp")
v = main.verify(main.Verify(phone=ph, otp=code)); tok = v["token"]; ok(tok and v["profile"] == {}, "verify")
ok(main.verify(main.Verify(phone=ph, otp=code))["token"] is None, "otp single use")
auth = "Bearer " + tok
ok(main.put_profile(main.ProfileIn(profile={**P, "bad": 1}), auth)["ok"], "save")
ok(main.get_profile(auth)["profile"] == P, "restore")
ok(raises(401, lambda: main.get_profile("Bearer " + tok[:-1] + "0")), "tampered token")
ok(raises(401, lambda: main.get_profile("Bearer é.1.2")), "non-ascii token")
ok(raises(401, lambda: main.get_profile(None)), "no token")
exp = f"9876543210.{int(time.time()) - 5}"; ok(raises(401, lambda: main.get_profile("Bearer " + exp + "." + main._sig(exp))), "expired token")
# --- AI tool loop with a fake Claude client
from types import SimpleNamespace as N
class Fake:
    calls = []
    class messages:
        @staticmethod
        def create(**k):
            Fake.calls.append({**k, "messages": list(k["messages"])}); i = len(Fake.calls)
            if i == 1: return N(stop_reason="tool_use", content=[N(type="tool_use", id="a", name="find_schemes", input={})])
            if i == 2: return N(stop_reason="tool_use", content=[N(type="tool_use", id="b", name="update_profile", input={"age": 30, "occupation": "farmer", "skipped": ["income"], "evil": 1})])
            if i == 3: return N(stop_reason="tool_use", content=[N(type="tool_use", id="c", name="find_schemes", input={})])
            return N(stop_reason="end_turn", content=[N(type="text", text="ठीक है")])
ai.client = Fake
rep, prof, res = ai.chat("hi", "hi", {"gender": "male"}, [{"role": "assistant", "content": "x"}, {"role": "user", "content": "y"}, "junk"], lambda p: main.match("hi", p))
ok(rep == "ठीक है" and prof == {"gender": "male", "age": 30, "occupation": "farmer", "income": "skip"}, f"chat profile {prof}")
ok(res and {x["id"] for x in res} >= {"pmkisan", "apy"}, "chat results")
ok(Fake.calls[0]["messages"][0]["role"] == "user" and len(Fake.calls[0]["messages"]) == 2, "history trimmed to start with user")
ok("Hindi" in Fake.calls[0]["system"], "reply language in prompt")
Fake.calls.clear(); ai.client = None
ok(raises(503, lambda: main.api_chat(main.ChatReq(message="hi"))), "chat without AI -> 503")
# --- app files
for f in list(main.FILES) + ["index.html"]:
    ok((main.BASE / f).exists(), f"missing {f}")
ok(json.loads((main.BASE / "manifest.json").read_text())["icons"], "manifest")
# --- Ayushman Bharat: income rule OR age 70+
r = {x["id"]: x["status"] for x in main.match("en", {"age": 75, "income": 900000})}
ok(r.get("pmjay") == "yes", f"pmjay 70+ {r}")
ok("pmjay" not in {x["id"] for x in main.match("en", {"age": 40, "income": 900000})}, "pmjay income too high")
ok({x["id"]: x["status"] for x in main.match("en", {"age": 40})}.get("pmjay") == "maybe", "pmjay unknown income")
# --- server read-aloud fallback (fake gTTS so no internet is needed for the test)
class FakeG:
    def __init__(self, text, lang, **k): ok(lang in ("en", "hi", "mr", "ta", "bn", "te"), "tts lang"); self.t = text
    def write_to_fp(self, fp): fp.write(b"MP3" + self.t.encode())
real_g = main.gTTS
main.gTTS = FakeG
ok(main.config()["tts"] is True, "config tts flag")
for l in LANGS:
    resp = main.tts(lang=l, text="नमस्ते"); ok(resp.media_type == "audio/mpeg" and resp.content.startswith(b"MP3"), f"tts {l}")
ok(raises(400, lambda: main.tts(lang="xx", text="hi")) and raises(400, lambda: main.tts(lang="ta", text="x" * 401)) and raises(400, lambda: main.tts(lang="ta", text=" ")), "tts validation")
main.gTTS = None
ok(main.config()["tts"] is False and raises(503, lambda: main.tts(lang="ta", text="hi")), "tts not installed -> 503")
main.gTTS = real_g
# --- launcher works from any folder
src = open(str(main.BASE / "run.py"), encoding="utf-8").read()
ok("os.chdir(HERE)" in src and "app_dir=HERE" in src, "run.py path fix")
print(f"ALL {n} CHECKS PASSED")
