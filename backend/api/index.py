"""Vercel Python Function entry point for the FastAPI application."""

from careerlens.composition import build_app

app = build_app()
