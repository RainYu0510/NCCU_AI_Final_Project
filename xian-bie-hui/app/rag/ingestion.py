"""Build a complete local snapshot, never during a web request."""
import csv
import hashlib
import io
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler

from app.tools.checks import normalize

ROOT = Path(__file__).resolve().parents[2] / "data"
INDEX = ROOT / "index" / "snapshot.json"
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REV = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
URLS = {"176455": "https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/29E8E643-88ED-4952-B21E-BD42A3B7108C/resource/5588B708-4232-4C24-9A24-E4771EB5486A/download",
        "38262": "https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/4F4DF9A5-DF4C-4EE8-A50D-869347D38D9E/resource/E88F36B3-F57D-49D5-8289-6A9B16A3F9BE/download"}
HEADERS = {"176455": "民國年月,網域,網站性質,法律依據,聲請單位",
           "38262": "編號,標題,發佈時間,發佈內容"}
LIMIT = 50_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(key):
    with build_opener(NoRedirect).open(URLS[key], timeout=35) as response:
        return response.read(LIMIT + 1), datetime.now(timezone.utc).isoformat()


def parse(key, raw, fetched):
    if not raw:
        raise ValueError("empty")
    if len(raw) > LIMIT or b"\0" in raw:
        raise ValueError("invalid")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = HEADERS[key].split(",")
    if next(reader, None) != header:
        raise ValueError("invalid")
    records = {}
    count = rejected = 0
    for row in reader:
        count += 1
        if len(row) != len(header):
            raise ValueError("invalid")
        if key == "176455":
            month, domain = row[:2]
            if not re.fullmatch(r"\d{5}", month):
                raise ValueError("invalid")
            date = datetime(1911 + int(month[:3]), int(month[3:]), 1).date().isoformat()
            try:
                name = normalize(domain.strip())
            except ValueError:
                rejected += 1
                continue
            records[name] = max(records.get(name, ""), date)
        else:
            number, title, when, body = row
            date = datetime.strptime(when, "%Y/%m/%d %H:%M").date().isoformat()
            if not number.isdecimal() or not title.strip() or not body.strip():
                raise ValueError("invalid")
            # Index only short titles. Keep raw free text out of the snapshot.
            title = re.sub(r"(?i)https?://\S+|[\w.+-]+@[\w.-]+|[a-z0-9.-]+\.[a-z]+|\d{4,}|<[^>]*>", " ", title)
            title = " ".join(title.split())[:120]
            if not title:
                raise ValueError("invalid")
            records[title] = max(records.get(title, ""), date)
    if not records:
        raise ValueError("empty" if not count else "invalid")
    if rejected > count * .01:
        raise ValueError("invalid")
    meta = dict(dataset_id=key, source_page="https://data.gov.tw/dataset/" + key,
                resource_url=URLS[key], fetched_at=fetched, data_as_of=max(records.values()),
                precision="month" if key == "176455" else "day", row_count=count,
                accepted_unique=len(records), rejected=rejected, schema_version=1,
                sha256=hashlib.sha256(raw).hexdigest(), license="政府資料開放授權條款第1版")
    return records, meta


def validate_vectors(matrix, count):
    import numpy as np
    if (matrix.shape != (count, 384) or not np.isfinite(matrix).all()
            or not np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=1e-4)):
        raise ValueError("invalid vectors")


def summary(title):
    topics = "客服 租屋 票券 求職 打工 轉帳 網購 投資 簡訊 假冒 詐騙 闢謠 銀行 補助 帳號 連結 釣魚 抽獎 廣告 網路".split()
    return "165 闢謠案例主題：" + ("、".join(t for t in topics if t in title) or "其他澄清")


def publish(snapshot, path=INDEX):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(snapshot, ensure_ascii=False, allow_nan=False).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(hashlib.sha256(payload).hexdigest().encode() + b"\n" + payload)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def build(source=fetch, path=INDEX):
    from .retrieval import Encoder
    domains, first = parse("176455", *source("176455"))
    titles, second = parse("38262", *source("38262"))
    cases = [dict(source_id="38262-" + hashlib.sha256((title + date).encode()).hexdigest()[:20],
                  excerpt=summary(title), source_date=date) for title, date in titles.items()]
    vectors = Encoder()(list(titles))
    validate_vectors(vectors, len(cases))
    manifest = dict(domains=first, cases=second, model=MODEL, revision=REV, index_version=1)
    publish(dict(manifest=manifest, domains=domains, cases=cases, vectors=vectors.tolist()), path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build()


