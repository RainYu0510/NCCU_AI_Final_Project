import json
import secrets
import sqlite3
from contextlib import contextmanager, closing
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from .scenarios import BANK, VERSION, grade


class Problem(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def invalid():
    raise Problem(400, "invalid_input", "請確認題目和選項。")


def conflict():
    raise Problem(409, "round_conflict", "此回合已結束或版本不符。")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


@contextmanager
def transaction(path, sid):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='sessions'").fetchone():
            sql = (Path(__file__).resolve().parents[2]/"docs/schema_v1.sql").read_text(encoding="utf-8-sig")
            for statement in sql.split(";"):
                if statement.strip():
                    db.execute(statement)
        cutoff = (datetime.now(timezone.utc)-timedelta(days=30)).isoformat(timespec="microseconds")
        db.execute("DELETE FROM sessions WHERE last_seen_at < ?", (cutoff,))
        stamp = now()
        db.execute("""INSERT INTO sessions VALUES (?,?,?) ON CONFLICT(id)
                      DO UPDATE SET last_seen_at=excluded.last_seen_at""", (sid,stamp,stamp))
        yield db


def plan(db, sid, review=False, category=None):
    eligible = {k for k,item in BANK.items() if category is None or item[0]["category"] == category}
    rows = db.execute("""SELECT category, scenario_id, score FROM rounds
                         JOIN attempts ON round_id=id WHERE session_id=?""", (sid,)).fetchall()
    stats, lowest = {}, {}
    for row in rows:
        category, key, score = row
        item = stats.setdefault(category,dict(category=category,incorrect_count=0,total_attempts=0))
        item["total_attempts"] += 1
        item["incorrect_count"] += score < 100
        lowest[key] = min(lowest.get(key,100), score)
    unseen = eligible - lowest.keys()
    def rank(key):
        category = BANK[key][0]["category"]
        return (-stats.get(category,{}).get("incorrect_count",0),key)
    key = min(unseen,key=rank,default=None)
    if not key and review:
        key = min(eligible & lowest.keys(),key=lambda k:(lowest[k],k),default=None)
    mean = None
    if rows:
        mean = float((Decimal(sum(row["score"] for row in rows))/len(rows)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP))
    return key, dict(completed_rounds=len(rows),mean_score=mean,
                     weaknesses=sorted(stats.values(),key=lambda x:(-x["incorrect_count"],x["category"])),
                     next_category=BANK[key][0]["category"] if key else None,
                     has_unseen_scenario=bool(unseen))


def read_progress(path,sid):
    from .challenge import stats
    empty = dict(completed_rounds=0,mean_score=None,weaknesses=[],
                 next_category=BANK[min(BANK)][0]["category"],has_unseen_scenario=True,challenge=stats(None,sid))
    if not Path(path).is_file():
        return empty
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='sessions'").fetchone():
            return empty
        cutoff = (datetime.now(timezone.utc)-timedelta(days=30)).isoformat(timespec="microseconds")
        if not db.execute("SELECT 1 FROM sessions WHERE id=? AND last_seen_at>=?",(sid,cutoff)).fetchone():
            return empty
        progress = plan(db,sid)[1]
        progress["challenge"] = stats(db,sid)
        active = db.execute("SELECT scenario_id FROM rounds WHERE session_id=? "
                            "AND status='active' AND scenario_version=?", (sid,VERSION)).fetchone()
        if active and active[0] in BANK:
            progress["next_category"] = BANK[active[0]][0]["category"]
        return progress


def start(path, sid, review, category=None, level=None):
    with transaction(path,sid) as db:
        row = db.execute("SELECT * FROM rounds WHERE session_id=? AND status='active'",(sid,)).fetchone()
        if row and row["scenario_version"]=="2" or not row and level is not None:
            from .challenge import begin
            return begin(db,sid,category,level,review,row)
        if row and (row["scenario_version"] != VERSION or row["scenario_id"] not in BANK):
            db.execute("DELETE FROM rounds WHERE id=? AND status='active' AND NOT EXISTS "
                       "(SELECT 1 FROM attempts WHERE round_id=rounds.id)", (row["id"],))
            row = None
            if level is not None:
                from .challenge import begin
                return begin(db,sid,category,level,review,None)
        if row:
            rid,key = row["id"],row["scenario_id"]
        else:
            key,_ = plan(db,sid,review,category)
            if not key:
                raise Problem(409,"no_unseen_scenario","本輪題目已完成，可開始複習。")
            rid = secrets.token_hex(24)
            db.execute("INSERT INTO rounds VALUES (?,?,?,?,?,'active',?,NULL)",
                       (rid,sid,key,VERSION,BANK[key][0]["category"],now()))
        return dict(round_id=rid,scenario=BANK[key][0],status="active"), 200 if row else 201


def inspect_round(db,sid,rid,action,signals):
    row = db.execute("SELECT * FROM rounds WHERE id=? AND session_id=?",(rid,sid)).fetchone()
    if not row:
        raise Problem(404,"round_not_found","找不到這個回合。")
    if row["scenario_version"] != VERSION:
        conflict()
    if row["status"] == "completed":
        saved = db.execute("SELECT * FROM attempts WHERE round_id=?",(rid,)).fetchone()
        if saved["action_id"] != action or json.loads(saved["signal_ids_json"]) != signals:
            conflict()
        return None, dict(round_id=rid,status="completed",score=saved["score"],
            action_correct=bool(saved["action_correct"]),
            feedback=dict(mode=saved["feedback_mode"],text=saved["feedback_text"]),
            **{k+"_signal_ids":json.loads(saved[k+"_signal_ids_json"]) for k in ("correct","missed","extra")})
    if row["scenario_version"] != VERSION or row["scenario_id"] not in BANK:
        conflict()
    return BANK[row["scenario_id"]], None


def answer(path,sid,rid,action,signals,coach):
    signals = sorted(signals)
    with transaction(path,sid) as db:
        item, result = inspect_round(db,sid,rid,action,signals)
        if result:
            return result
        try:
            marks = grade(item,action,signals)
        except ValueError:
            invalid()
    feedback = coach(item,marks)
    with transaction(path,sid) as db:
        current, result = inspect_round(db,sid,rid,action,signals)
        if result:
            return result
        if current != item:
            conflict()
        stamp = now()
        db.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (rid,action,json.dumps(signals),marks["action_correct"],
                    *(json.dumps(marks[k+"_signal_ids"]) for k in ("correct","missed","extra")),
                    marks["score"],feedback["mode"],feedback["text"],stamp))
        db.execute("UPDATE rounds SET status='completed',completed_at=? WHERE id=?",(stamp,rid))
        return dict(round_id=rid,status="completed",feedback=feedback,**marks)



def completed_category(path,sid,rid):
    with transaction(path,sid) as db:
        row = db.execute("SELECT status,category FROM rounds WHERE session_id=? AND id=?", (sid,rid)).fetchone()
        if not row:
            raise Problem(404,"round_not_found","找不到這個回合。")
        if row["status"] != "completed":
            raise Problem(409,"not_completed","請先作答。")
        return row["category"]

