"""Claude integration: free-text, multilingual conversation with tool use.
Claude talks and extracts facts; the rules engine (via find_schemes) decides eligibility."""
import os, json
try:
    import anthropic
except ImportError:
    anthropic = None

_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
client = (anthropic.Anthropic(api_key=_key, timeout=30.0, max_retries=2)
          if anthropic and _key and not _key.startswith("your-") else None)
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
LANGS = {"en": "English", "hi": "Hindi", "mr": "Marathi", "ta": "Tamil", "bn": "Bengali", "te": "Telugu"}

SYSTEM = """You are Scheme Mitra, a friendly assistant helping Indian citizens find government welfare schemes.
Use very simple words and replies of at most 3 sentences, in the citizen's own language and script.
Collect: age, gender, occupation, family yearly income (INR), category (general/obc/sc/st), pucca house (yes/no).
Ask ONE question at a time. Call update_profile as soon as they state facts (convert '2 lakh' to 200000).
If they do not know or refuse a fact, record it in 'skipped' and move on; never ask for it again. Never guess missing facts.
When you know at least 3 facts, or they ask for results, call find_schemes. NEVER decide eligibility yourself:
only use find_schemes output, explain each result simply, mention key documents, and tell them to confirm on the official portal.
For complex cases suggest visiting the nearest CSC or district office.
Write plain text only: no markdown, no bullet symbols, no asterisks, no emojis."""

FIELDS = ["age", "gender", "occupation", "income", "category", "has_house"]
ENUMS = {"gender": ["male", "female", "other"], "occupation": ["farmer", "student", "worker", "business", "other"],
         "category": ["general", "obc", "sc", "st"], "has_house": ["yes", "no"]}
LIM = {"age": (1, 120), "income": (0, 10**9)}
TOOLS = [
    {"name": "update_profile", "description": "Save facts the citizen actually stated, and fields they do not know or refuse to share.",
     "input_schema": {"type": "object", "properties": {
         "age": {"type": "integer"}, "income": {"type": "integer", "description": "family yearly income in INR"},
         **{k: {"type": "string", "enum": v} for k, v in ENUMS.items()},
         "skipped": {"type": "array", "items": {"type": "string", "enum": FIELDS}}}}},
    {"name": "find_schemes", "description": "Run the eligibility rules engine on the saved profile.",
     "input_schema": {"type": "object", "properties": {}}},
]


def clean(d):
    """Validate tool input from the model; anything unexpected is dropped."""
    d = d if isinstance(d, dict) else {}
    out = {}
    sk = d.get("skipped")
    if isinstance(sk, list):
        out.update({f: "skip" for f in sk if f in FIELDS})
    for k, v in d.items():
        if k in LIM and isinstance(v, (int, float)) and not isinstance(v, bool) and LIM[k][0] <= v <= LIM[k][1]:
            out[k] = int(v)
        elif k in ENUMS and v in ENUMS[k]:
            out[k] = v
    return out


def chat(message, lang, profile, history, run_rules):
    profile = dict(profile or {})
    msgs = []
    for m in (history or [])[-12:]:
        if (isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str) and m["content"].strip()):
            if msgs or m["role"] == "user":          # conversation must start with a user turn
                msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": message})
    system = (f"{SYSTEM}\nReply in {LANGS.get(lang, lang)}.\n"
              f"Known facts (skip = citizen does not know): {json.dumps(profile, ensure_ascii=False)}")
    results = None
    for _ in range(5):
        r = client.messages.create(model=MODEL, max_tokens=800, system=system, tools=TOOLS, messages=msgs)
        if r.stop_reason != "tool_use":
            text = "".join(b.text for b in r.content if b.type == "text").strip()
            return text or "…", profile, results
        msgs.append({"role": "assistant", "content": r.content})
        out = []
        for b in r.content:
            if b.type != "tool_use":
                continue
            if b.name == "update_profile":
                profile.update(clean(b.input))
                res = {"saved": profile}
            elif sum(1 for v in profile.values() if v != "skip") < 3:
                res = {"error": "Not enough facts yet. Ask the citizen more questions first.",
                       "unanswered": [f for f in FIELDS if f not in profile]}
            else:
                results = run_rules(profile)
                res = {"schemes": [{k: x[k] for k in ("name", "status", "benefit", "docs", "link")} for x in results],
                       "unanswered": [f for f in FIELDS if f not in profile]}
            out.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(res, ensure_ascii=False)})
        msgs.append({"role": "user", "content": out})
    raise RuntimeError("AI tool loop did not finish")
