"""Vercel Serverless Function entrypoint exposing the FastAPI application."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Default to writable /tmp storage on Vercel serverless if STORAGE_PATH is not explicitly set
os.environ.setdefault("STORAGE_PATH", "/tmp/jobs_store.json")
os.environ.setdefault("ENABLE_LOCAL_SCHEDULER", "false")

from app.main import app  # noqa: E402, F401
