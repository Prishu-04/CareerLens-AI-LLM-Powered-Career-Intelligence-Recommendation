"""Vercel ASGI entrypoint for the FastAPI application."""

from careerlens.composition import build_app

app = build_app()
