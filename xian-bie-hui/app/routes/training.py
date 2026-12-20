import re
import sqlite3
import time
from threading import Lock
from flask import request, session, jsonify
from app.services.training import Problem, read_progress, start, answer, invalid
from app.providers.coach import explain
from app.services.training import completed_category
from app.services.practice import TOPICS, guide, question
from app.services.challenge import investigate, finish


def install_training(app):
    path = app.config["TRAINING_DB"]
    lock = Lock()
    attempts, reflections, busy = {}, {}, set()
    gates = [Lock() for _ in range(64)]

    @app.errorhandler(Problem)
    def problem(exc):
        return jsonify(error=dict(code=exc.code,message=exc.message)),exc.status

    @app.errorhandler(sqlite3.Error)
    def database_error(_):
        return jsonify(error=dict(code="storage_error",message="暫時無法讀寫訓練進度。")),500

    @app.get("/api/training/progress")
    def progress():
        if not session.get("sid"):
            raise Problem(403,"forbidden","請重新載入頁面。")
        return read_progress(path,session["sid"])

    @app.post("/api/training/start")
    def begin():
        body = request.get_json(silent=True)
        if (not isinstance(body,dict) or set(body)-{"review","category","level"}
                or type(body.get("level",0)) is not int or body.get("level",0) not in range(5)
                or ("category" in body and (not isinstance(body["category"],str) or body["category"] not in TOPICS))
                or not isinstance(body.get("review",False),bool)):
            invalid()
        return start(path,session["sid"],body.get("review",False),body.get("category"),body.get("level"))

    @app.post("/api/training/clue")
    @app.post("/api/training/finish")
    def challenge():
        b=request.get_json(silent=True)
        clue=request.path.endswith("/clue")
        keys={"round_id","source"} if clue else {"round_id","action","signals","verdict","reason"}
        if not clue and isinstance(b,dict) and "scope" in b:
            keys.add("scope")
        if not isinstance(b,dict) or set(b)!=keys or not all(
                isinstance(b[k],str) and len(b[k])<=300 and not re.search(r"[\ud800-\udfff]",b[k])
                for k in keys-{"signals"}):
            invalid()
        rid=b["round_id"]
        if not re.fullmatch("[a-f0-9]{48}",rid):
            invalid()
        sid=session["sid"]
        if clue:
            return investigate(path,sid,rid,b["source"])
        ids=b["signals"]
        if (not isinstance(ids,list) or len(ids)>4 or not all(isinstance(i,str) for i in ids)
                or len(set(ids))!=len(ids)):
            invalid()
        with gates[hash(rid)%len(gates)]:
            return finish(app,path,sid,rid,b)

    @app.post("/api/training/answer")
    def submit():
        body = request.get_json(silent=True)
        if not isinstance(body,dict) or set(body)!={"round_id","action_id","signal_ids"}:
            invalid()
        rid,action,signals = body["round_id"],body["action_id"],body["signal_ids"]
        if (not isinstance(rid,str) or not re.fullmatch("[a-zA-Z0-9_-]{1,100}",rid)
                or not isinstance(action,str) or not re.fullmatch("a[0-9]+",action)
                or not isinstance(signals,list) or len(signals)>8
                or not all(isinstance(x,str) and re.fullmatch("s[0-9]+",x) for x in signals)
                or len(set(signals))!=len(signals)):
            invalid()
        sid = session["sid"]

        def coach(item,marks):
            with lock:
                now = time.monotonic()
                for key in list(attempts):
                    attempts[key] = [t for t in attempts[key] if now-t < 60]
                    if not attempts[key]:
                        del attempts[key]
                if len(attempts.get(sid,[])) >= 10:
                    raise Problem(429,"rate_limit","請稍後再試。")
                attempts.setdefault(sid,[]).append(now)
            return explain(app,item,marks)

        with gates[hash(rid)%len(gates)]:
            result = answer(path,sid,rid,action,signals,coach)
            return dict(result,question=question(result))


    @app.post("/api/training/reflect")
    def reflect():
        body = request.get_json(silent=True)
        if (not isinstance(body,dict) or set(body)!={"round_id","reason"}
                or not isinstance(body["round_id"],str)
                or not re.fullmatch("[a-zA-Z0-9_-]{1,100}",body["round_id"])
                or not isinstance(body["reason"],str) or not 1<=len(body["reason"].strip())<=300
                or any(0xD800<=ord(c)<=0xDFFF for c in body["reason"])):
            invalid()
        sid = session["sid"]
        category = completed_category(path,sid,body["round_id"])
        with lock:
            now = time.monotonic()
            for key in list(reflections):
                reflections[key] = [t for t in reflections[key] if now-t<60]
                if not reflections[key]:
                    del reflections[key]
            if sid in busy or len(reflections.get(sid,[]))>=5:
                raise Problem(429,"rate_limit","請稍後再試。")
            busy.add(sid)
            reflections.setdefault(sid,[]).append(now)
        try:
            return guide(app,category,body["reason"].strip())
        finally:
            with lock:
                busy.discard(sid)
