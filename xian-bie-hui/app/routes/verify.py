import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import Lock
from flask import request, session, render_template, jsonify
from app.services.verify import verify
from app.services.practice import topic
from app.services.warnings import notice


def install(app):
    lock = Lock()
    hits, active, ip_hits = {}, set(), {}
    pool = ThreadPoolExecutor(max_workers=2)

    @lru_cache(maxsize=1)
    def knowledge():
        from app.rag.retrieval import Knowledge
        return app.config.get("KNOWLEDGE") or Knowledge()

    if app.config.get("OPENAI_API_KEY") and not app.testing:
        # Load the local index early; otherwise the first query spends the AI time budget on it.
        pool.submit(knowledge)

    @lru_cache(maxsize=1)
    def provider():
        if "PROVIDER" in app.config:
            return app.config["PROVIDER"]
        if app.config.get("OPENAI_API_KEY"):
            from app.providers.configured import OpenAIProvider
            return OpenAIProvider(app.config["OPENAI_API_KEY"], app.config["MODEL_NAME"])

    @app.get("/")
    def home():
        session.permanent = True
        session.setdefault("sid", secrets.token_hex(24))
        session.setdefault("csrf", secrets.token_hex(32))
        return render_template("index.html")

    def error(status, code, message):
        return jsonify(error=dict(code=code, message=message)), status

    @app.errorhandler(413)
    def large(_):
        return error(413, "too_large", "請縮短輸入。")

    def release(sid):
        with lock:
            active.discard(sid)

    @app.before_request
    def protect_posts():
        if request.method != "POST":
            return
        sid = session.get("sid")
        token = request.headers.get("X-CSRF-Token", "")
        if (not sid or not token or not token.isascii()
                or not secrets.compare_digest(token, session.get("csrf", ""))
                or request.headers.get("Origin") != request.host_url.rstrip("/")):
            return error(403, "forbidden", "請重新載入頁面。")
        if request.mimetype != "application/json":
            return error(415, "unsupported_media_type", "請提供 JSON。")
        with lock:
            current = time.perf_counter()
            ip = hash(request.remote_addr)
            for key in list(ip_hits):
                ip_hits[key] = [t for t in ip_hits[key] if current-t < 60]
                if not ip_hits[key]:
                    del ip_hits[key]
            if len(ip_hits.get(ip,[])) >= 20:
                return error(429, "rate_limit", "請稍後再試。")
            ip_hits.setdefault(ip,[]).append(current)

    @app.post("/api/verify")
    def endpoint():
        sid = session["sid"]
        body = request.get_json(silent=True)
        if (not isinstance(body, dict) or set(body) - {"text","payment_status"}
                or not isinstance(body.get("text"), str)
                or not 1 <= len(body["text"].strip()) <= 2000
                or any(0xD800 <= ord(c) <= 0xDFFF for c in body["text"])
                or body.get("payment_status", "unknown") not in ("unknown","already_paid","not_paid")):
            return error(400, "invalid_input", "請輸入有效內容。")
        now = time.monotonic()
        with lock:
            for key in list(hits):
                hits[key] = [t for t in hits[key] if now-t < 60]
                if not hits[key]:
                    del hits[key]
            if sid in active or len(hits.get(sid, [])) >= 5 or len(active)>=4:
                return error(429, "rate_limit", "請稍後再試。")
            hits.setdefault(sid, []).append(now)
            active.add(sid)
        payment = body.get("payment_status","unknown")

        def invoke(payload):
            if time.monotonic() - now >= 20:
                raise TimeoutError
            client = provider()
            if time.monotonic() - now >= 20:
                raise TimeoutError
            return client(payload)

        def work():
            enabled = app.config.get("PROVIDER") or app.config.get("OPENAI_API_KEY")
            return verify(body["text"].strip(), payment, knowledge(), invoke if enabled else None)

        job = pool.submit(work)
        job.add_done_callback(lambda _: release(sid))
        try:
            result = job.result(timeout=35)
            result["training_category"] = topic(body["text"])
            result["local_notice"] = notice(body["text"],result["evidence"])
            return jsonify(result)
        except TimeoutError:
            job.cancel()
            result = verify(body["text"], payment, None, None)
            result["limitations"] = ["查證逾時，僅保留本機規則結果。"]
            result["local_notice"] = notice(body["text"],result["evidence"])
            result["training_category"] = topic(body["text"])
            return jsonify(result)
        except Exception:
            return error(500, "internal_error", "查證暫時無法完成。")





