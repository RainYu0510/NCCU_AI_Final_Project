"""Version 2. The server owns each branch and never stores learners' prose."""
import json
import hmac
import random
import re
import secrets
import unicodedata
from .cases import CASES
from .training import transaction, invalid, conflict, Problem, now
from .verify import SENSITIVE
from .practice import PROMPTS
from app.providers.coach import choose

LIMITS = dict(signal=25, source=25, evidence=20, decision=20, reason=10)
VERDICTS = {"常":"符合一般流程，照常核對", "疑":"資訊不足，還需查證", "高":"明顯高風險，先停止操作"}
SCOPE = ("已取得直接佐證或反證","直接查詢仍沒有定論","僅確認了周邊資訊")
SCHEMA = """CREATE TABLE IF NOT EXISTS investigations (
    round_id TEXT PRIMARY KEY REFERENCES rounds(id) ON DELETE CASCADE,
    branch TEXT, result TEXT, signature TEXT)"""


def history(db, sid):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='investigations'").fetchone():
        return []
    return [json.loads(r[0]) for r in db.execute(
        """SELECT result FROM investigations JOIN rounds ON rounds.id=round_id
        WHERE session_id=? AND status='completed' ORDER BY completed_at""", (sid,))]


def suggested(rows):
    if len(rows)<3:
        return 1
    mean = sum(r["score"] for r in rows[-3:])/3
    return min(4,max(1,rows[-1]["level"] + (mean>=85) - (mean<60)))


def pick(rows, category=None, level=0, review=False):
    target = level or suggested(rows)
    latest = {r["key"]: r["score"] for r in rows}
    pool = [k for k,c in CASES.items() if (not category or category==c.category)
            and (not level or c.level==level)]
    unseen = [k for k in pool if k not in latest]
    if review and not unseen:
        return min(pool,key=lambda k:(latest[k], k),default=None)
    def rank(k):
        c = CASES[k]
        losses = sum(100-score for key,score in latest.items() if CASES[key].category==c.category)
        return abs(target-c.level), -losses, k
    return min(unseen,key=rank,default=None)


def stats(db,sid):
    rows = history(db,sid) if db else []
    scores = {k: round(100*sum(r["points"][k] for r in rows)/v/len(rows))
              for k,v in LIMITS.items()} if rows else {}
    active = db.execute("SELECT scenario_id FROM rounds WHERE session_id=? AND status='active'",(sid,)).fetchone() if db else None
    key = active[0] if active and active[0] in CASES else pick(rows,review=True)
    return dict(skills=scores, unique=len({r["key"] for r in rows}), count=len(rows),
                target=suggested(rows), next_level=CASES[key].level,
                category=CASES[key].category, active=bool(active))


def choices(rid,group,items):
    pairs = list(items)
    random.Random(rid+group).shuffle(pairs)
    return {group+str(i):value for i,value in enumerate(pairs)}


def options(rid,c):
    return dict(source=choices(rid,"p",[c.source,c.secondary]),
                signal=choices(rid,"s",([*c.risks.split("、")] if c.risks else [])+c.neutral.split("、")),
                action=choices(rid,"a",[c.action,*c.other.split("、")]),
                verdict=choices(rid,"v",VERDICTS.values()))


def view(rid,key,branch):
    c = CASES[key]
    parts = options(rid,c)
    q = dict(round_id=rid,category=c.category,level=c.level,text=c.text)
    if not branch:
        return dict(q,source=parts["source"])
    primary = parts["source"][branch]==c.source
    if c.level>=3:
        parts["scope"]=choices(rid,"b",SCOPE)
    return dict(q,chosen=parts.pop("source")[branch], clue=c.clue if primary else c.partial,**parts)


def begin(db,sid,category,level,review,row):
    db.execute(SCHEMA)
    if row:
        rid,key = row["id"],row["scenario_id"]
        branch = db.execute("SELECT branch FROM investigations WHERE round_id=?",(rid,)).fetchone()[0]
        return view(rid,key,branch),200
    key = pick(history(db,sid),category,level,review)
    if not key:
        raise Problem(409,"no_unseen_scenario","這組題目已完成。")
    rid = secrets.token_hex(24)
    db.execute("INSERT INTO rounds VALUES (?,?,?,'2',?,'active',?,NULL)",(rid,sid,key,CASES[key].category,now()))
    db.execute("INSERT INTO investigations(round_id) VALUES (?)",(rid,))
    return view(rid,key,None),201


def lookup(db,sid,rid):
    if not db.execute("SELECT 1 FROM rounds WHERE id=? AND session_id=? AND scenario_version='2'",(rid,sid)).fetchone():
        raise Problem(404,"round_not_found","找不到這個挑戰。")
    return db.execute("""SELECT scenario_id,branch,result FROM rounds JOIN investigations
                        ON id=round_id WHERE id=?""",(rid,)).fetchone()


def investigate(path,sid,rid,branch):
    with transaction(path,sid) as db:
        key,prior,result = lookup(db,sid,rid)
        if result or (prior and prior!=branch):
            conflict()
        if branch not in options(rid,CASES[key])["source"]:
            invalid()
        db.execute("UPDATE investigations SET branch=? WHERE round_id=?",(branch,rid))
        return view(rid,key,branch)


def reasoning(c,reason):
    if re.search(r"(?:不用|不必|無須|不會|不想|不要|不需要|懶得|不|免)(?:再|去|自己|另行)?(?:核對|查|確認|核實|求證|聯絡|比對|詢問|致電|打給)",reason):
        return 0
    topic = {"rent":"屋主|房東|授權|轉租|租約|出租|契約|點交|收款",
             "job":"雇主|公司|職涯|合約|職缺|學校|人資|招募|聘書|實習",
             "tickets":"平台|票|主辦|轉讓|轉贈|訂單|退款|場次",
             "support":"客服|訂單|工單|退貨|平台|單號|維修|來電|官網|收件"}[c.category]
    relevant = bool(re.search(topic,reason))
    method = bool(re.search("核對|查詢|確認|查證|核實|求證|聯絡|比對|查閱|查清|詢問|致電|打給|不符|無法證明",reason))
    return 5*(relevant+method)


def score(key,rid,branch,body):
    c = CASES[key]
    opts = options(rid,c)
    if not branch:
        conflict()
    if any(body[k] not in opts[k] for k in ("action","verdict")) or not set(body["signals"])<=opts["signal"].keys():
        invalid()
    primary = opts["source"][branch]==c.source
    expected = set(c.risks.split("、")) if c.risks else set()
    given = {opts["signal"][i] for i in body["signals"]}
    missed,extra = sorted(expected-given),sorted(given-expected)
    # Only a direct check resolves the one-transfer limit.
    verdict = "高" if key=="tickets-5" and primary else c.verdict
    scope=None
    evidence=20*(opts["verdict"][body["verdict"]]==VERDICTS[verdict])
    if c.level>=3:
        options_scope=choices(rid,"b",SCOPE)
        if body.get("scope") not in options_scope:
            invalid()
        scope=SCOPE[2] if not primary else SCOPE[int(verdict=="疑")]
        evidence=evidence//2+10*(options_scope[body["scope"]]==scope)
    elif "scope" in body:
        invalid()
    points = dict(signal=int(0.5+25*max(0,1-(len(missed)+len(extra))/max(1,len(expected)))),
                  source=25*primary,evidence=evidence,
                  decision=20*(opts["action"][body["action"]]==c.action),reason=reasoning(c,body["reason"]))
    return dict(key=key,level=c.level,scope=scope,points=points,score=sum(points.values()),missed=missed,extra=extra,
                signals=sorted(expected),best=c.action,verdict=VERDICTS[verdict],source=c.source,clue=c.clue)


def tutor(app,c,marks):
    _,basic,advanced = PROMPTS[c.category]
    prompts = {"success":advanced} if marks["points"]["reason"]==10 else {"missed":basic}
    prompts["action"] = ("如果只能取得間接線索，你還需要哪一份證明？" if marks["points"]["source"]
                         else f"「{c.secondary}」能證明什麼？為什麼還要{c.source}？")
    if marks["missed"]:
        prompts["extra"] = f"如果忽略「{marks['missed'][0]}」，可能會做出什麼錯誤決定？"
    try:
        focus = choose(app,c.category,prompts.copy())
        if focus in prompts:
            return dict(mode="ai",question=prompts[focus])
    except Exception:
        pass
    return dict(mode="fallback",question=prompts.get("extra") or prompts.get("missed") or prompts["action"])


def finish(app,path,sid,rid,body):
    reason = unicodedata.normalize("NFKC",body["reason"]).strip()
    screened=re.sub(r"索取(?:一次性)?驗證碼(?=[,!?，。！？、\s]|$)","索取機密",reason)
    if SENSITIVE.search(screened) or re.search(r"https?://",reason,re.I):
        raise Problem(400,"privacy","請移除網址、帳密或個資，只描述判斷方式。")
    body["reason"]=reason
    body["signals"].sort()
    signature=hmac.new(str(app.secret_key).encode(),json.dumps(body,sort_keys=True).encode(),"sha256").hexdigest()
    def replay(db,saved):
        stored=db.execute("SELECT signature FROM investigations WHERE round_id=?",(rid,)).fetchone()[0]
        if not hmac.compare_digest(signature,stored):
            conflict()
        return json.loads(saved)
    with transaction(path,sid) as db:
        key,branch,saved = lookup(db,sid,rid)
        c = CASES[key]
        if len(reason)<(12 if c.level==4 else 4):
            raise Problem(400,"short","請再補充判斷依據和查證方式。")
        if saved:
            return replay(db,saved)
        result = score(key,rid,branch,body)
    result["coach"]=tutor(app,c,result)
    result["round_id"]=rid
    with transaction(path,sid) as db:
        _,_,saved = lookup(db,sid,rid)
        if saved:
            return replay(db,saved)
        stamp=now()
        db.execute("UPDATE investigations SET result=?, signature=? WHERE round_id=?",(json.dumps(result,ensure_ascii=False),signature,rid))
        db.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (rid,body["action"],json.dumps(body["signals"]),int(bool(result["points"]["decision"])),
                    *(json.dumps([i for i,t in options(rid,c)["signal"].items() if t in labels])
                      for labels in (set(result["signals"])-set(result["missed"]),result["missed"],result["extra"])),
                    result["score"],result["coach"]["mode"],result["coach"]["question"],stamp))
        db.execute("UPDATE rounds SET status='completed',completed_at=? WHERE id=?",(stamp,rid))
        return result
