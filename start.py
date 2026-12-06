#!/usr/bin/env python3
"""KS-2/КС-3 Document Platform — startup."""
import sys, subprocess, os, webbrowser, time
from pathlib import Path

BASE = Path(__file__).resolve().parent
BACK = BASE / "backend"
WEB = BASE / "web"

def install():
    print(">> Установка зависимостей…")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(BACK / "requirements.txt")], check=True)

def run():
    print(">> Запуск бэкенда на http://127.0.0.1:8000 …")
    subprocess.run([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"], cwd=str(BACK))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "install":
        install()
    else:
        run()
