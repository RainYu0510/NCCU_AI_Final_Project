import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from app import create_app
from app.services.scenarios import BANK, grade


class TrainingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.sqlite"
        self.coach = Mock(return_value="action")
        self.app = create_app(dict(TESTING=True,TRAINING_DB=self.path,TRAINING_COACH=self.coach,
                                   OPENAI_API_KEY=None,SECRET_KEY="fixture"))
        self.client = self.app.test_client()
        self.headers = self.login(self.client)

    def login(self,c):
        c.get("/")
        with c.session_transaction() as s:
            return {"Origin":"http://localhost","X-CSRF-Token":s["csrf"]}

    def post(self,path="start",**data):
        return self.client.post("/api/training/"+path,headers=self.headers,json=data)

    def progress(self):
        return self.client.get("/api/training/progress").json

    def reply(self,rid,a="a1",signals=None):
        return self.post("answer",round_id=rid,action_id=a,signal_ids=signals or [])

    def test_course(self):
        self.assertIsNone(self.progress()["mean_score"])
        for i in range(8):
            r = self.post(review=True)
            self.assertEqual(r.status_code,201)
            q = r.json["scenario"]
            self.assertEqual(set(q),{"id","category","text","action_options","signal_options"})
            _,a,signals,_ = BANK[q["id"]]
            result = self.reply(r.json["round_id"],a,signals)
            self.assertEqual(result.json["score"],100)
        self.assertFalse(self.progress()["has_unseen_scenario"])
        self.assertEqual(self.post().status_code,409)
        self.assertEqual(self.post(review=True).json["scenario"]["id"],"01")
        self.assertEqual(self.progress()["completed_rounds"],8)

    def test_repeat(self):
        rid = self.post().json["round_id"]
        self.assertEqual(self.post().json["round_id"],rid)
        first = self.reply(rid,"a1",["s2","s1"]).json
        self.assertEqual(first["feedback"]["mode"],"ai")
        self.assertEqual(first,self.reply(rid,"a1",["s1","s2"]).json)
        self.assertEqual(self.reply(rid).status_code,409)
        self.coach.assert_called_once()
        self.assertEqual(self.progress()["completed_rounds"],1)
        self.assertEqual(self.progress()["next_category"],"rent")
        self.assertEqual(self.post().json["scenario"]["id"],"05")

    def test_foreign(self):
        rid = self.post().json["round_id"]
        other = self.app.test_client()
        r = other.post("/api/training/answer",headers=self.login(other),
                       json=dict(round_id=rid,action_id="a1",signal_ids=[]))
        self.assertEqual(r.status_code,404)
        self.assertEqual(self.progress()["completed_rounds"],0)
        self.coach.assert_not_called()

    def test_validation(self):
        self.assertEqual(self.client.post("/api/training/start",json={}).status_code,403)
        self.assertEqual(self.post(review=1).status_code,400)
        rid = self.post().json["round_id"]
        for signals in (["s1","s1"],[{}],["s8"],["x"]):
            self.assertEqual(self.reply(rid,"a1",signals).status_code,400)
        self.assertEqual(self.reply(rid,"a9").status_code,400)
        self.assertEqual(self.reply("other").status_code,404)
        self.coach.assert_not_called()

    def test_failure(self):
        self.coach.side_effect = TimeoutError
        result = self.reply(self.post().json["round_id"]).json
        self.assertEqual(result["feedback"]["mode"],"fallback")
        self.assertEqual(result["score"],0)
        self.assertEqual(self.progress()["mean_score"],0)

    def test_grading(self):
        self.assertEqual(grade(BANK["01"],"a2",["s1"])["score"],75)
        self.assertEqual(grade(BANK["01"],"a2",["s1","s2"])["score"],50)
        item = (BANK["01"][0],"a1",["s1","s2","s3","s4"],"")
        self.assertEqual(grade(item,"a1",["s1"])["score"],63)

    def test_expiry(self):
        self.reply(self.post().json["round_id"])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE sessions SET last_seen_at='2000-01-01'")
        self.assertEqual(self.progress()["completed_rounds"],0)
        self.post()
        with closing(sqlite3.connect(self.path)) as db, db:
            self.assertEqual(db.execute("SELECT count(*) FROM attempts").fetchone()[0],0)

    def test_untrusted_coach(self):
        self.coach.return_value = "<script>"
        result = self.reply(self.post().json["round_id"]).json
        self.assertEqual(result["feedback"]["mode"],"fallback")
        self.assertNotIn("<script>",str(result))


    def test_parallel_submit(self):
        from concurrent.futures import ThreadPoolExecutor
        rid = self.post().json["round_id"]
        cookie = self.client.get_cookie("session").value
        def send(_):
            other = self.app.test_client()
            other.set_cookie("session",cookie)
            return other.post("/api/training/answer",headers=self.headers,
                              json=dict(round_id=rid,action_id="a1",signal_ids=[])).json
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(send,range(2)))
        self.assertEqual(results[0],results[1])
        self.assertEqual(self.progress()["completed_rounds"],1)
        self.coach.assert_called_once()

    def test_restart(self):
        cfg = dict(TESTING=True,TRAINING_DB=self.path,SECRET_KEY=None,OPENAI_API_KEY=None)
        c = create_app(cfg).test_client()
        h = self.login(c)
        rid = c.post("/api/training/start",headers=h,json={}).json["round_id"]
        second = create_app(cfg).test_client()
        second.set_cookie("session",c.get_cookie("session").value)
        resumed = second.post("/api/training/start",headers=h,json={})
        self.assertEqual(resumed.json["round_id"],rid)

    def test_review_lowest(self):
        failed = None
        for i in range(8):
            r = self.post().json
            key = r["scenario"]["id"]
            _,a,signals,_ = BANK[key]
            if i==2:
                failed = key
                signals = []
            self.reply(r["round_id"],a,signals)
        self.assertEqual(self.post(review=True).json["scenario"]["id"],failed)


    def test_stale_active(self):
        old = self.post().json["round_id"]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE rounds SET scenario_version=''old''".replace("''","'"))
        fresh = self.post()
        self.assertEqual(fresh.status_code,201)
        self.assertNotEqual(fresh.json["round_id"],old)

    def test_progress_read_only(self):
        self.assertEqual(self.progress()["completed_rounds"],0)
        self.assertFalse(self.path.exists())

    def test_all_feedback(self):
        self.coach.return_value = "missed"
        result = self.reply(self.post().json["round_id"]).json
        self.assertIn("較安全的做法",result["feedback"]["text"])
        self.assertIn("漏看",result["feedback"]["text"])

    def test_verify_to_reflection(self):
        from test_verify import Fixture
        self.app.config.update(KNOWLEDGE=Fixture(), PROVIDER=None)
        result = self.client.post("/api/verify",headers=self.headers,json={"text":"買演唱會門票"}).json
        self.assertEqual(result["training_category"],"tickets")
        started = self.post(category=result["training_category"]).json
        self.assertEqual(started["scenario"]["category"],"tickets")
        self.assertEqual(self.progress()["next_category"],"tickets")
        rid = started["round_id"]
        self.assertEqual(self.post(category="job").json["round_id"],rid)
        first = self.reply(rid,"a3",["s2","s3"]).json
        self.assertEqual(first,self.reply(rid,"a3",["s3","s2"]).json)
        self.assertIn("？",first["question"])
        previous = self.progress()
        marker = "PRIVATE_MARKER"
        r = self.post("reflect",round_id=rid,reason=marker+"找主辦方核實").json
        self.assertEqual(r["mode"],"ai")
        self.assertNotIn(marker,str(r)+str(self.coach.call_args_list))
        self.assertNotIn(marker.encode(),self.path.read_bytes())
        self.assertEqual(previous,self.progress())

    def test_selection_scope(self):
        for bad in (None, [], "bad"):
            self.assertEqual(self.post(category=bad).status_code,400)
        for key in ("02","06"):
            q = self.post(category="job").json
            self.assertEqual(q["scenario"]["id"],key)
            self.reply(q["round_id"])
        self.assertTrue(self.progress()["has_unseen_scenario"])
        self.assertEqual(self.post(category="job").status_code,409)
        # a1 scores 50 on 02 and 0 on 06.
        self.assertEqual(self.post(category="job",review=True).json["scenario"]["id"],"06")

    def test_topics(self):
        from app.services.practice import topic
        for text,expected in (("房東","rent"),("兼職","job"),("票券","tickets"),
                              ("客服","support"),("租屋打工",None),("客服驗證碼",None),("午安",None)):
            self.assertEqual(topic(text),expected)

    def test_reflection_guard(self):
        rid = self.post().json["round_id"]
        for reason in ("",None,"a"*301,{}):
            self.assertEqual(self.post("reflect",round_id=rid,reason=reason).status_code,400)
        self.assertEqual(self.post("reflect",round_id=rid,reason="想查證").status_code,409)
        self.reply(rid,"a2",["s1","s3"])
        c = self.app.test_client()
        r = c.post("/api/training/reflect",headers=self.login(c),json=dict(round_id=rid,reason="其他"))
        self.assertEqual(r.status_code,404)
        self.assertEqual(self.post("reflect",round_id=rid,reason="密碼").json["mode"],"fallback")
        self.coach.assert_not_called()
        self.coach.side_effect = TimeoutError
        for i in range(4):
            self.assertEqual(self.post("reflect",round_id=rid,reason="不查證").json["mode"],"fallback")
        self.assertEqual(self.post("reflect",round_id=rid,reason="其他").status_code,429)
        self.assertEqual(self.coach.call_count,4)


    def test_busy_coach(self):
        from app.providers.coach import SLOTS
        rid = self.post().json["round_id"]
        with SLOTS, SLOTS:
            self.assertEqual(self.reply(rid).json["feedback"]["mode"],"fallback")
            result = self.post("reflect",round_id=rid,reason="看看房東的證明")
            self.assertEqual(result.json["mode"],"fallback")
        self.coach.assert_not_called()
