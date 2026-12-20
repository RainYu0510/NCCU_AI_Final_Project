import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import Mock

from app import create_app
from app.services.cases import CASES
from app.services.challenge import VERDICTS, SCOPE, pick, suggested, reasoning, score, view


def code(choices,value):
    return next(i for i,v in choices.items() if v==value)


def response(q,c):
    primary=q["chosen"]==c.source
    risk="高" if c==CASES["tickets-5"] and primary else c.verdict
    extra={}
    if c.level>=3:
        extra["scope"]=code(q["scope"],SCOPE[2 if not primary else int(risk=="疑")])
    return dict(round_id=q["round_id"],action=code(q["action"],c.action),
                verdict=code(q["verdict"],VERDICTS[risk]),**extra,
                signals=[i for i,v in q["signal"].items() if v in c.risks.split("、")],
                reason="我會先自行核對房東的出租授權證明")


class Challenges(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"test.sqlite"
        self.ai=Mock(return_value="action")
        self.app=create_app(dict(TESTING=True,TRAINING_DB=self.path,TRAINING_COACH=self.ai,SECRET_KEY="fixture"))
        self.client=self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as s:
            self.headers={"Origin":"http://localhost","X-CSRF-Token":s["csrf"]}

    def post(self,route,**data):
        return self.client.post("/api/training/"+route,json=data,headers=self.headers)

    def test_bank(self):
        self.assertEqual(Counter(c.category for c in CASES.values()),dict.fromkeys(["job","rent","tickets","support"],6))
        for cat in ("rent","job","support","tickets"):
            self.assertEqual({c.level for c in CASES.values() if c.category==cat},{1,2,3,4})
        for op in (min,max):
            hits=0
            for c in CASES.values():
                sizes=list(map(len,[c.action,*c.other.split("、")]))
                hits+=(sizes[0]==op(sizes))/sizes.count(op(sizes))
            self.assertLess(hits,11)
        for key,c in CASES.items():
            rid="session-"+key
            first=view(rid,key,None)
            self.assertNotIn("clue",first)
            for branch,name in first["source"].items():
                q=view(rid,key,branch)
                self.assertEqual(len(set(q["signal"].values())),4)
                self.assertEqual(q["clue"],c.clue if name==c.source else c.partial)
                b=response(q,c)
                b["reason"]="自行查證房東、公司、票券平台與客服"
                result=score(key,rid,branch,b)
                self.assertEqual(result["score"],100 if name==c.source else 75)
        self.assertGreater(len({code(view(str(i),"rent-0","p0")["action"],CASES["rent-0"].action) for i in range(20)}),1)

    def test_plan(self):
        rows=[]
        for i in range(24):
            k=pick(rows)
            self.assertNotIn(k,[r["key"] for r in rows])
            rows.append(dict(key=k,level=CASES[k].level,score=100 if i else 0))
        self.assertIsNone(pick(rows))
        self.assertEqual(pick(rows,review=True),rows[0]["key"])
        for mean,target in [(59,1),(60,2),(84,2),(85,3)]:
            self.assertEqual(suggested([dict(score=mean,level=2)]*3),target)

    def test_path_and_replay(self):
        q=self.post("start",level=4,category="rent").json
        rid=q["round_id"]
        self.assertEqual(self.post("start",level=1).json,q)
        self.assertEqual(self.post("clue",round_id=rid,source="z").status_code,400)
        c=CASES["rent-5"]
        branch=code(q["source"],c.source)
        result=self.post("clue",round_id=rid,source=branch).json
        self.assertEqual(result,self.post("start",level=0).json)
        self.assertEqual(self.post("clue",round_id=rid,source=next(i for i in q["source"] if i!=branch)).status_code,409)
        b=response(result,c)
        for reason in ("短","請先告訴我驗證碼與密碼再查核","12345678901234"):
            self.assertEqual(self.post("finish",**dict(b,reason=reason)).status_code,400)
        self.assertEqual(self.post("finish",**dict(b,action="a99")).status_code,400)
        res=self.post("finish",**b).json
        self.assertEqual(res["score"],100)
        self.assertEqual(res["coach"]["mode"],"ai")
        self.assertEqual(self.post("finish",**b).json,res)
        self.assertEqual(self.post("finish",**dict(b,reason="我會先找房東確認租約上的金額")).status_code,409)
        self.assertEqual(self.post("answer",round_id=rid,action_id=b["action"],signal_ids=b["signals"]).status_code,409)
        self.ai.assert_called_once()
        self.assertNotIn(b["reason"],str(self.ai.call_args))
        self.assertNotIn(b["reason"].encode(),self.path.read_bytes())
        p=self.client.get("/api/training/progress").json
        self.assertEqual(p["challenge"]["count"],1)
        self.assertEqual(len(p["challenge"]["skills"]),5)

    def test_legacy_and_auth(self):
        r=self.post("start").json
        self.assertEqual(r,self.post("start",level=2).json)
        self.post("answer",round_id=r["round_id"],action_id="a2",signal_ids=["s1","s3"])
        q=self.post("start",level=1).json
        self.assertEqual(self.client.get("/api/training/progress").json["challenge"]["count"],0)
        other=self.app.test_client()
        other.get("/")
        with other.session_transaction() as s:
            headers=dict(self.headers,**{"X-CSRF-Token":s["csrf"]})
        self.assertEqual(other.post("/api/training/clue",headers=headers,json=dict(round_id=q["round_id"],source="p0")).status_code,404)

    def test_offline(self):
        self.ai.side_effect=TimeoutError
        q=self.post("start",level=1,category="rent").json
        second=self.post("clue",round_id=q["round_id"],source="p0").json
        c=next(c for c in CASES.values() if c.text==q["text"])
        res=self.post("finish",**response(second,c)).json
        self.assertEqual(res["coach"]["mode"],"fallback")
        self.assertEqual(reasoning(c,"我不會查證房東"),0)
        for level in (-1,True,[],5):
            self.assertEqual(self.post("start",level=level).status_code,400)

    def test_concept_only(self):
        q=self.post("start",level=2,category="support").json
        q=self.post("clue",round_id=q["round_id"],source="p0").json
        b=response(q,CASES["support-2"])
        b["reason"]="客服索取驗證碼，先向原客服求證"
        self.assertEqual(self.post("finish",**dict(b,reason=b["reason"]+"123456")).status_code,400)
        self.assertEqual(self.post("finish",**b).status_code,200)
