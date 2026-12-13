# Scheme Mitra – AI Government Scheme Assistant (EY IS-9)

## Run
- **Windows:** double-click `start.bat`  · **Mac/Linux:** `./start.sh`
  (creates the virtual environment, installs everything, starts the app and opens the browser)
- Manual (terminal inside this folder):
      python -m venv .venv
      .venv\Scripts\activate            (Mac/Linux: source .venv/bin/activate)
      python -m pip install -r requirements.txt
      python run.py                     (or press F5 in VS Code)
- Check everything: `python selftest.py`  -> "ALL ... CHECKS PASSED"
- If `python run.py` says packages are missing: `python -m pip install -r requirements.txt` (inside the activated .venv)

## AI chat (optional)
Copy `.env.example` to `.env`, replace `your-key-here` with your Anthropic key, restart. No key = guided questions only (all 6 languages).
If the AI fails the app tells you and switches to guided mode. Errors are printed in the terminal as `[AI ERROR] ...`.

## Languages & voice
English, Hindi, Marathi, Tamil, Bengali, Telugu - all text translated; AI chat answers in the chosen language.
- **Voice input (🎤)** needs **Chrome or Edge**, microphone permission and internet (the browser sends audio to its speech service).
  Say a number in digits ("35", "2 lakh") or the option ("किसान", "விவசாயி"); native digits work too. If it is not understood, type or tap.
- **Read aloud (🔊)** order: a voice installed on your device -> the app's own server voice (gTTS, needs internet, works for all 6 languages) -> Hindi voice for Marathi.
  Optional device voices: Windows Settings > Time & language > Speech > Add voices; Android Settings > Text-to-speech (Google).
- On a phone over Wi-Fi (not localhost) browsers block the microphone unless the page is HTTPS (use ngrok or deploy).

## Login
OTP is shown on screen in demo mode (`DEMO_OTP=1`) and printed in the terminal. Set `DEMO_OTP=0` and add an SMS gateway in `send_otp` for real use.
OTP expires in 5 minutes, 5 attempts, 30 s between requests; login lasts 7 days. Profile is stored per phone number in `app.db`.

## Files
`main.py` API + rules engine · `ai.py` Claude tool use · `data.py` + `translations.py` schemes, questions, 6 languages · `index.html` app · `sw.js`/`manifest.json` PWA
Rules are simplified demo data: always confirm on the official portal.
