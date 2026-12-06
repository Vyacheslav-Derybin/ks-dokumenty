#!/usr/bin/env python3
"""Vercel serverless entry point for KS-2/КС-3 app."""
import os
import sys

# Добавляем backend в путь, чтобы импортировать app.main
_BACKEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend")
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

from app.main import app  # noqa: E402

# Vercel ожидает переменную app (ASGI)
handler = app
