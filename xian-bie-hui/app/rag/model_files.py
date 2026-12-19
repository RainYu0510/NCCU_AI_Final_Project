"""Fetch only pinned model files. Do not accept user-supplied model paths."""
import hashlib
import json
import shutil
from pathlib import Path
from urllib.request import urlopen
from .ingestion import INDEX, MODEL, REV

DIRECTORY = INDEX.parent / "model"
HASHES = json.loads(Path(__file__).with_name("model_hashes.json").read_text())


def valid(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def prepare(download=False):
    for name, expected in HASHES.items():
        path = DIRECTORY / name
        if valid(path, expected):
            continue
        if not download:
            raise ValueError("missing or damaged model")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".part")
        try:
            with urlopen(f"https://huggingface.co/{MODEL}/resolve/{REV}/{name}", timeout=120) as src:
                with temp.open("wb") as dest:
                    shutil.copyfileobj(src, dest)
            if not valid(temp, expected):
                raise ValueError("model checksum mismatch")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


if __name__ == "__main__":
    prepare(download=True)
