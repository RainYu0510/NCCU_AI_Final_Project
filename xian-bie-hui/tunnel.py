"""Loopback HTTPS tunnel origin. Public demo never calls paid models."""
import re
import sys
from pathlib import Path
from waitress import serve
from app import create_app


def tunnel_app(host):
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if len(host) > 253 or not re.fullmatch(rf"{label}(?:\.{label})+", host):
        raise ValueError("Expected a DNS hostname only")
    return create_app(dict(
        TRUSTED_HOSTS=[host], SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_NAME="__Host-demo", OPENAI_API_KEY=None,
        TRAINING_DB=Path(__file__).resolve().parent / "instance" / "public.sqlite",
    ))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tunnel.py demo.example.org")
    serve(tunnel_app(sys.argv[1].lower()), host="127.0.0.1", port=5076,
          url_scheme="https", max_request_body_size=16384)
