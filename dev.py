#!/usr/bin/env python3
"""Starts the whole project on your machine: python dev.py

Installs what is missing, prepares the database and opens the app in a Telegram
emulator. No bot token needed. With a token in .env it starts the real bot.
"""

import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
BOT = ROOT / "bot"
FRONTEND = ROOT / "frontend"
WINDOWS = os.name == "nt"

API_PORT = 8000
APP_PORT = 5173
MANAGERS = ("uv", "poetry", "pip")


def run(*command: str | Path, cwd: Path = ROOT) -> None:
    subprocess.run([str(part) for part in command], cwd=cwd, check=True)


def tool(name: str) -> str | None:
    """The full path, because on Windows yarn and npx are .cmd files."""
    return shutil.which(name)


def venv_python(folder: Path) -> Path:
    return folder / ("Scripts/python.exe" if WINDOWS else "bin/python")


def install_python(manager: str) -> Path:
    """Install the packages and return the Python that has them."""
    if manager == "uv":
        run("uv", "sync", "--quiet")
    elif manager == "poetry":
        run("poetry", "install", "--quiet")
        info = ["poetry", "env", "info", "--executable"]
        return Path(subprocess.check_output(info, cwd=ROOT, text=True).strip())
    else:
        if sys.version_info < (3, 13):
            sys.exit("Python 3.13 or newer is needed. Or install uv, it brings its own Python.")
        python = venv_python(ROOT / ".venv")
        if not python.exists():
            run(sys.executable, "-m", "venv", ROOT / ".venv")
        run(python, "-m", "pip", "install", "--quiet", "-r", "requirements.txt")
    return venv_python(ROOT / ".venv")


def install_frontend() -> list[str]:
    """Install the packages and return the command that runs yarn."""
    npx = tool("npx")
    if npx is None:
        sys.exit("Node.js 22 or newer is needed: https://nodejs.org")
    yarn = [tool("yarn")] if tool("yarn") else [npx, "--yes", "yarn@1.22.22"]
    run(*yarn, "install", "--frozen-lockfile", "--silent", cwd=FRONTEND)
    return yarn


def is_open(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def wait_for(port: int, process: subprocess.Popen) -> None:
    while not is_open(port):
        if process.poll() is not None:
            sys.exit("A server did not start, the reason is above.")
        time.sleep(0.2)


def has_bot_token(python: Path) -> bool:
    code = "from config.env import env; print(env('TELEGRAM_BOT_TOKEN'))"
    return bool(subprocess.check_output([python, "-c", code], cwd=BACKEND, text=True).strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the project locally.")
    parser.add_argument("--with", dest="manager", choices=MANAGERS, help="Python package manager")
    parser.add_argument("--no-browser", action="store_true")
    options = parser.parse_args()
    manager = options.manager or ("uv" if tool("uv") else "pip")

    for port in (API_PORT, APP_PORT):
        if is_open(port):
            sys.exit(f"Port {port} is busy. Stop the program that uses it and try again.")

    print(f"Installing packages with {manager} and yarn")
    python = install_python(manager)
    yarn = install_frontend()

    os.environ["DJANGO_DEBUG"] = "true"
    # The bot and the API must agree on a secret, locally any value will do.
    os.environ.setdefault("BOT_SECRET", secrets.token_hex(16))
    run(python, "manage.py", "migrate", "--verbosity", "0", cwd=BACKEND)
    run(python, "manage.py", "demo", cwd=BACKEND)

    processes = [
        subprocess.Popen([python, "manage.py", "runserver", str(API_PORT)], cwd=BACKEND),
        subprocess.Popen([*yarn, "--silent", "dev", "--port", str(APP_PORT)], cwd=FRONTEND),
    ]
    try:
        wait_for(API_PORT, processes[0])
        wait_for(APP_PORT, processes[1])
        address = f"http://localhost:{APP_PORT}"
        if has_bot_token(python):
            processes.append(subprocess.Popen([python, "bot.py"], cwd=BOT))
            print(f"\nThe bot is running. The app is at {address}, Telegram needs it over https.\n")
        else:
            print(f"\nReady: {address}\nAdmin: {address}/admin/ login 1, password admin\n")
            if not options.no_browser:
                webbrowser.open(address)
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes:
            process.terminate()


if __name__ == "__main__":
    main()
