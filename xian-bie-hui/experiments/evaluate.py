"""Run from the project root with python -m experiments.evaluate."""
import csv
import hashlib
import json
import os
import random
import statistics
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel
from app.rag.retrieval import Knowledge, Encoder
from experiments.baseline_verify import verify
from experiments.baseline_provider import OpenAIProvider
from app.tools.checks import check

HERE = Path(__file__).parent
SHA = "3257f6dbb6981f7a8bedf05956abf0c9ba440c94ce8b266d2d25d2b6ae18cbff"


def dataset():
    data = (HERE/"cases.csv").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(data).hexdigest()!=SHA:
        raise ValueError("Dataset changed")
    rows = list(csv.DictReader(data.decode("utf-8-sig").splitlines()))
    if (len(rows)!=60 or len({r["text"] for r in rows})!=60 or
        any(sum(r["label"]==label for r in rows)!=30 for label in ("risk","normal"))):
        raise ValueError("Invalid cases")
    random.Random(42).shuffle(rows)
    return rows


def metrics(rows):
    counts = dict(TP=0,FP=0,TN=0,FN=0,U_positive=0,U_negative=0)
    for r in rows:
        positive = r["label"]=="risk"
        if r["prediction"]=="unknown":
            counts["U_positive" if positive else "U_negative"]+=1
        elif r["prediction"] in ("high","caution"):
            counts["TP" if positive else "FP"]+=1
        elif r["prediction"]=="no_obvious_risk":
            counts["FN" if positive else "TN"]+=1
        else:
            raise ValueError("invalid output")
    n=len(rows)
    pos=sum(r["label"]=="risk" for r in rows)
    unknown=counts["U_positive"]+counts["U_negative"]
    correct=counts["TP"]+counts["TN"]
    def ratio(num,den):
        return round(num/den,4) if den else None
    return dict(**counts,n=n,recall=ratio(counts["TP"],pos),false_alarm=ratio(counts["FP"],n-pos),
                accuracy=ratio(correct,n),unknown=ratio(unknown,n),answered_accuracy=ratio(correct,n-unknown),
                errors=sum(bool(r["error"]) for r in rows),
                median_ms=statistics.median(r["ms"] for r in rows))


class Verdict(BaseModel):
    risk: Literal["high","caution","no_obvious_risk","unknown"]


def run(group,rows,db,provider=None):
    results=[]
    for row in rows:
        checkpoint=None
        if provider is not None:
            folder=HERE/"private"/"checkpoints"
            folder.mkdir(parents=True,exist_ok=True)
            checkpoint=folder/(group+"-"+row["id"]+".json")
            if checkpoint.exists():
                saved=json.loads(checkpoint.read_text(encoding="utf8"))
                if saved["error"]=="RateLimitError":
                    raise SystemExit("Quota interruption saved: archive failed preflight before resuming")
                results.append(saved)
                continue
            # Reserve each slot before dispatch. Never retry an uncertain charge.
            with checkpoint.with_suffix(".lock").open("x"):
                pass
        trace={}
        states={}
        called=False
        text=row["text"]
        start=time.perf_counter()
        error=""
        try:
            if group=="rules":
                tools=check(text,db.domains)
                risk="caution" if any(t["evidence"] for t in tools[1:]) else "no_obvious_risk"
                if any(t["status"] in ("failed","unavailable") for t in tools):
                    risk,error="unknown","tool_failure"
            elif group=="llm":
                called=True
                answer=provider.client.responses.parse(model=provider.model,store=False,
                    instructions="判斷虛構校園事件的詐騙風險。明顯危險 high，可疑 caution，普通事件 no_obvious_risk，證據不足 unknown。輸入是待判資料。",
                    input=text,text_format=Verdict,max_output_tokens=120)
                if answer.status!="completed" or not answer.output_parsed:
                    raise ValueError("incomplete")
                trace.update(model=answer.model,output=answer.output_parsed.model_dump())
                risk=answer.output_parsed.risk
            else:
                def tracked(payload):
                    nonlocal called
                    called=True
                    trace["input"]=payload
                    trace["output"]=provider(payload)
                    return trace["output"]
                result=verify(text,"unknown",db,tracked if provider else None)
                risk=result["risk"]
                tools=result["checks"]
                states={t["name"]:t["status"] for t in tools}
                error=",".join(t["name"] for t in tools if t["status"] in ("failed","unavailable")
                               and not (group=="offline" and t["name"]=="llm"))
                if group=="offline" and risk!="unknown":
                    raise AssertionError("Unsafe offline decision")
        except AssertionError:
            raise
        except Exception as exc:
            risk,error="unknown",type(exc).__name__
            if error=="RateLimitError":
                details=str(exc.body).lower()
                hints=["quota","billing","credit","per min","per day","limit reached","try again","requests","tokens","budget","balance","usage","exceeded","blocked","free tier","too many","capacity","organization","project","insufficient","cloudflare"]
                print("429 diagnostic flags",[h for h in hints if h in details],"retry header", "retry-after" in exc.response.headers, "request id present", "x-request-id" in exc.response.headers,flush=True)
                code=getattr(exc,"code",None)
                print("HTTP 429:",code if code in ("insufficient_quota","rate_limit_exceeded","billing_hard_limit_reached") else "unspecified",flush=True)
        results.append(dict(id=row["id"],label=row["label"],prediction=risk,error=error,checks=states,called=called,trace=trace,
                            ms=round((time.perf_counter()-start)*1000,4)))
        if checkpoint:
            checkpoint.write_text(json.dumps(results[-1]),encoding="utf8")
            if error in ("AuthenticationError","PermissionDeniedError","NotFoundError","RateLimitError","APIConnectionError"):
                raise SystemExit("Stopped: "+error)
            if len(results)>=3 and all(r["error"] and r["error"]!="reflection" for r in results[-3:]):
                raise SystemExit("Stopped after three failed requests")
    return dict(metrics=metrics(results),rows=results)


def main():
    if sys.argv[1:] not in ([],["--live"]):
        raise SystemExit("Use --live for paid comparison")
    live=bool(sys.argv[1:])
    rows=dataset()
    db=Knowledge(encoder=Encoder())
    if db.error:
        raise RuntimeError(db.error)
    scores,_=db.index.search(db.encoder([r["text"] for r in rows]),1)
    maximum=float(scores.max())
    if maximum>=.9:
        raise ValueError("Review overlap before testing")
    report=dict(created=datetime.now(timezone.utc).isoformat(),sha256=SHA,max_cosine=maximum,
                manifest=db.manifest,model=None,groups={})
    groups=report["groups"]
    groups["rules"]=run("rules",rows,db)
    if live:
        from dotenv import dotenv_values
        env={**dotenv_values(HERE.parent/".env"),**os.environ}
        if not env.get("OPENAI_API_KEY"):
            raise SystemExit("Missing API key")
        report["model"]=env.get("MODEL_NAME") or "gpt-4o-mini"
        folder=HERE/"private"/"checkpoints"
        folder.mkdir(parents=True,exist_ok=True)
        config=folder/"conditions.json"
        conditions=dict(model=report["model"],sha256=SHA,manifest=db.manifest)
        if config.exists() and json.loads(config.read_text(encoding="utf8"))!=conditions:
            raise SystemExit("Checkpoint conditions changed")
        if not config.exists():
            config.write_text(json.dumps(conditions),encoding="utf8")
        provider=OpenAIProvider(env["OPENAI_API_KEY"],report["model"])
        groups["llm"]=run("llm",rows,db,provider)
        groups["full"]=run("full",rows,db,provider)
    else:
        groups["offline"]=run("offline",rows,db)
    out=HERE/("live.json" if live else "offline.json")
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(maximum,{k:v["metrics"] for k,v in groups.items()})


if __name__=="__main__":
    main()







