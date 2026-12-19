import os
import secrets
from pathlib import Path
from dotenv import dotenv_values
from flask import Flask, jsonify
from .routes.verify import install
from .routes.training import install_training


def create_app(config=None):
    app = Flask(__name__)
    env = {**dotenv_values(Path(app.root_path).parent / ".env"), **os.environ}
    app.config.update(SECRET_KEY=env.get("SECRET_KEY"),
                      OPENAI_API_KEY=env.get("OPENAI_API_KEY"),
                      MODEL_NAME=env.get("MODEL_NAME") or "gpt-4o-mini",
                      TRAINING_DB=Path(app.instance_path)/"training.sqlite",
                      PERMANENT_SESSION_LIFETIME=30*86400,
                      MAX_CONTENT_LENGTH=16384, SESSION_COOKIE_SAMESITE="Lax")
    app.config.update(config or {})

    if not app.secret_key:
        # Preserve anonymous training progress across local restarts.
        keyfile = Path(app.config["TRAINING_DB"]).parent / "session.key"
        keyfile.parent.mkdir(parents=True, exist_ok=True)
        try:
            with keyfile.open("x",encoding="ascii") as stream:
                stream.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        key = keyfile.read_text(encoding="ascii").strip()
        if len(key) != 64:
            raise RuntimeError("Invalid local session key")
        app.secret_key = key

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return jsonify(status="ok", stage="bootstrap")

    install(app)
    install_training(app)
    return app


