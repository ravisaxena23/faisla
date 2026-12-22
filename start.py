"""Set up and run Faisla with one command. Works on Mac, Windows and Linux.

    python3 start.py         open the web page
    python3 start.py chat    try the group bot in this window, no Telegram needed
    python3 start.py test    run every check and the evals

With a Gemini key:
    python3 start.py key     save the key in .env on this computer
    python3 start.py gemini  score Gemini on the evals

With a Telegram bot token in .env:
    python3 start.py bot     run the group bot

On Windows use "py start.py". The first run needs the internet to install packages.
"""
# Kept to old Python syntax, so an old Python can say what is wrong.
import getpass
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
VENV = os.path.join(ROOT, ".venv")
ENV = os.path.join(ROOT, ".env")
PY = os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")
# Python 3.9 gets older packages. One has a flaw that matters only on Windows. See SECURITY.md.
LEAST = (3, 10) if os.name == "nt" else (3, 9)


def works(cmd, least=LEAST):
    try:
        check = "import sys; sys.exit(sys.version_info < %r)" % (least,)
        return subprocess.call(cmd + ["-c", check], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0
    except OSError:
        return False


def use_new_python():
    """Hand over to Python 3.10 or newer if there is one. Python 3.9 will do on Mac and Linux."""
    if sys.version_info >= (3, 10):
        return
    for name in ("python3.13", "python3.12", "python3.11", "python3.10", "python3"):
        path = shutil.which(name)
        if path and works([path], (3, 10)):
            sys.exit(subprocess.call([path] + sys.argv))
    if sys.version_info < LEAST:
        sys.exit("Faisla needs Python %d.%d or newer. This is %d.%d.\n"
                 "Install it from https://www.python.org/downloads/ and run this again." % (LEAST + sys.version_info[:2]))


def install():
    """Install once, and again only when pyproject.toml changes."""
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as f:
        want = hashlib.sha256(f.read()).hexdigest()
    mark = os.path.join(VENV, "faisla-installed")
    if os.path.exists(mark) and works([PY]):
        with open(mark) as f:
            if f.read() == want:
                return
    print("Setting up. This takes a minute the first time.")
    if not works([PY]):
        venv.create(VENV, with_pip=True, clear=os.path.exists(VENV))
    # The pip in Apple's Python is too old to install this project, so it is updated first.
    pip = [PY, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
    if subprocess.call(pip + ["--upgrade", "pip"]) or subprocess.call(pip + ["-e", ROOT + "[dev]"]):
        sys.exit("Could not install the packages. Check the internet connection and run this again.")
    with open(mark, "w") as f:
        f.write(want)


def free_port():
    for port in range(8000, 8020):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)):
                return port
    sys.exit("Ports 8000 to 8019 are all in use.")


def open_when_ready(url):
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/status", timeout=1).close()
        except OSError:
            time.sleep(0.1)
        else:
            print("\nFaisla is running at %s\nClick \"Use sample chat\". Press Ctrl+C here to stop.\n" % url)
            webbrowser.open(url)
            return


def read_env():
    """The filled-in lines of .env. Git ignores that file."""
    found = {}
    if os.path.exists(ENV):
        with open(ENV) as f:
            for line in f:
                name, sep, value = line.strip().partition("=")
                if sep and value.strip() and not name.startswith("#"):
                    found[name.strip()] = value.strip().strip("'\"")
    return found


def save_key():
    key = getpass.getpass("Paste the Gemini key and press Enter. It will not be shown: ").strip()
    if len(key) < 20 or any(c.isspace() for c in key):
        sys.exit("That does not look like a key. Nothing was saved.")
    old = ENV if os.path.exists(ENV) else os.path.join(ROOT, ".env.example")
    with open(old) as f:
        lines = [x for x in f.read().splitlines() if not x.startswith("GEMINI_API_KEY=")]
    with os.fdopen(os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write("\n".join(["GEMINI_API_KEY=" + key] + lines) + "\n")
    print("Saved in .env on this computer. Next: python3 start.py gemini")


def run(*args):
    try:
        return subprocess.call([PY] + list(args), cwd=ROOT, env=dict(read_env(), **dict(os.environ, PYTHONUTF8="1")))
    except KeyboardInterrupt:
        return 0


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "web"
    if what not in ("web", "chat", "test", "key", "gemini", "bot"):
        sys.exit(__doc__)
    if what == "key":
        return save_key()
    use_new_python()
    install()
    if what == "gemini":
        sys.exit(run("-m", "evals.run", "--extractor", "gemini", "--details", "--save", "evals/gemini-result.txt"))
    if what == "bot":
        sys.exit(run("-m", "faisla.telegram"))
    if what == "chat":
        sys.exit(run("-m", "faisla.tryout"))
    if what == "test":
        failed = 0
        for args in (["-m", "ruff", "check", "."], ["-m", "mypy", "faisla", "evals"], ["-m", "pytest", "-q"],
                     ["-m", "evals.run"], ["-m", "evals.attack"]):
            print("\n== " + " ".join(args[1:]), flush=True)
            failed |= run(*args)
        print("\nSomething failed. See above." if failed else "\nEverything passed.")
        sys.exit(1 if failed else 0)
    port = free_port()
    threading.Thread(target=open_when_ready, args=("http://127.0.0.1:%d" % port,), daemon=True).start()
    sys.exit(run("-m", "uvicorn", "faisla.app:app", "--port", str(port), "--log-level", "warning"))


if __name__ == "__main__":
    main()
