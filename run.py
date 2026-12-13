"""Start the app:  python run.py   -> opens http://127.0.0.1:8000 (or the next free port)"""
import os, socket, sys, threading, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)                       # works no matter which folder VS Code or the terminal started in
sys.path.insert(0, HERE)
try:
    import uvicorn, fastapi          # noqa: F401
except ImportError:
    print("\n  Packages are missing. Run:  python -m pip install -r requirements.txt")
    print("  (or double-click start.bat / run ./start.sh - they do everything for you)\n")
    sys.exit(1)


def is_free(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


if __name__ == "__main__":
    port = next(p for p in range(8000, 8021) if is_free(p))
    url = f"http://127.0.0.1:{port}"
    print(f"\n  Scheme Mitra running at {url}  (Ctrl+C to stop)\n  Use Chrome or Edge for voice.\n")
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    uvicorn.run("main:app", host="127.0.0.1", port=port, reload=True, app_dir=HERE)
