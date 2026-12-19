"""Vercel entrypoint (Project Root Directory = backend).

Vercel's Python runtime looks for an ASGI `app` in index.py. The same code runs
unchanged on an always-on host; there IBOTS_ROLE defaults to `all`.
"""
from api.app import app  # noqa: F401
