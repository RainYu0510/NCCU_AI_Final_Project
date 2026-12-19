"""Local demo with remote AI disabled and separate training records."""
from app import create_app

if __name__ == "__main__":
    create_app(dict(OPENAI_API_KEY=None, TRAINING_DB="instance/preview.sqlite")).run(
        host="127.0.0.1", port=5074, debug=False)
