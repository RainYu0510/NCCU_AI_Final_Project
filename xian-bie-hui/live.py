"""Loopback only. Never start a paid provider when the key is absent."""
from app import create_app

if __name__ == "__main__":
    app = create_app(dict(SESSION_COOKIE_NAME="verify_live", TRUSTED_HOSTS=["127.0.0.1"]))
    if not app.config.get("OPENAI_API_KEY"):
        raise SystemExit("Missing OPENAI_API_KEY in .env")
    app.run(host="127.0.0.1", port=5075, debug=False)
