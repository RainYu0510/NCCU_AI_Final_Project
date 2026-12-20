"""Run from project root using python -m tests.run_browser."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import subprocess
from werkzeug.serving import make_server
from app import create_app

if __name__ == "__main__":
    Path("data/raw").mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as root:
        app=create_app(dict(OPENAI_API_KEY=None,TRAINING_DB=Path(root)/"preview.sqlite",SECRET_KEY="fixture"))
        with make_server("127.0.0.1",0,app) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                subprocess.run(["node","tests/browser.cjs"],check=True,
                               env=dict(os.environ,PREVIEW_URL=f"http://127.0.0.1:{server.server_port}/"))
            finally:
                server.shutdown()
