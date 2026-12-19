"""Local-only inference and FAISS cosine search over untrusted official titles."""
import hashlib
import json
from datetime import date
from .ingestion import INDEX, MODEL, REV, validate_vectors
from app.tools.checks import check


class Encoder:
    def __init__(self):
        from .model_files import prepare
        prepare()
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(str(INDEX.parent / "model"), device="cpu",
                                         trust_remote_code=False, local_files_only=True)

    def __call__(self, texts):
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def stale(meta, days):
    try:
        age = (date.today() - date.fromisoformat(meta["data_as_of"])).days
        return not 0 <= age <= days
    except (KeyError, ValueError, TypeError):
        return True


class Knowledge:
    def __init__(self, path=INDEX, encoder=None):
        self.domains = self.manifest = None
        self.encoder = encoder
        self.error = "invalid"
        try:
            raw = path.read_bytes()
            if not raw:
                self.error = "empty"
                return
            digest, payload = raw.split(b"\n", 1)
            if digest != hashlib.sha256(payload).hexdigest().encode():
                return
            obj = json.loads(payload)
            meta = obj["manifest"]
            if (meta["model"], meta["revision"], meta["index_version"]) != (MODEL, REV, 1):
                return
            if not obj["domains"] or not obj["cases"]:
                self.error = "empty"
                return
            if not isinstance(obj["domains"], dict) or not isinstance(obj["cases"], list):
                return
            for key in ("cases", "domains"):
                if len(obj[key]) != meta[key]["accepted_unique"]:
                    return
            self.manifest, self.domains = meta, obj["domains"]
            self.cases = obj["cases"]
            import faiss
            import numpy as np
            matrix = np.asarray(obj["vectors"], dtype="float32")
            validate_vectors(matrix, len(self.cases))
            self.index = faiss.IndexFlatIP(384)
            self.index.add(matrix)
            self.error = None
        except FileNotFoundError:
            self.error = "missing"
        except (ImportError, OSError):
            self.error = "unavailable"
        except (ValueError, KeyError, TypeError, RuntimeError):
            pass

    def search(self, text):
        result = dict(name="rag", status="unavailable", evidence=[], reason=self.error)
        if self.error:
            return result
        if not text.strip():
            return dict(result, status="no_match", reason="empty_query")
        try:
            if self.encoder is None:
                self.encoder = Encoder()
            query = self.encoder([text])
            validate_vectors(query, 1)
            scores, ids = self.index.search(query, min(3, len(self.cases)))
            for score, i in zip(scores[0], ids[0]):
                if i >= 0 and score >= .55:
                    case = self.cases[i]
                    result["evidence"].append(dict(case, id="case:" + case["source_id"],
                        kind="case", source_page="https://data.gov.tw/dataset/38262"))
        except Exception:
            return dict(result, evidence=[], reason="inference_failed")
        match = bool(result["evidence"])
        result.update(status="match" if match else "no_match", reason=None if match else "no_similar")
        if stale(self.manifest["cases"], 14):
            result["status"] = "stale"
        return result

    def run(self, text):
        checks = check(text, self.domains)
        if checks[1]["status"] in ("match", "no_match") and stale(self.manifest["domains"], 62):
            checks[1]["status"] = "stale"
        checks.append(self.search(text))
        return checks

