"""Paired v1/v2 evaluation. No network unless --live is specified."""
import csv
import hashlib
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from dotenv import dotenv_values
from .evaluate import HERE, dataset, metrics
from . import baseline_verify, baseline_provider
from app.providers import configured
from app.services import verify
from app.rag.retrieval import Knowledge, Encoder

SHA="c33abcded16bc44755aac42ffd1b16154148264bee14a4fbef76b40a339cd0e6"
ROOT=HERE.parent
CACHE=HERE/"private"/"phase65"
SOURCES=["app/tools/checks.py","app/rag/ingestion.py","app/rag/retrieval.py",
         "app/services/context.py","app/services/verify.py","app/providers/configured.py",
         "experiments/baseline_verify.py","experiments/baseline_provider.py"]


def rows():
    raw=(HERE/"holdout.csv").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("holdout changed")
    items=list(csv.DictReader(raw.decode().splitlines()))
    if (len(items)!=60 or len(set(x["text"] for x in items))!=60 or
        len(set(x["id"] for x in items))!=60 or
        any(sum(x["label"]==v for x in items)!=30 for v in ("risk","normal"))):
        raise ValueError("holdout invalid")
    random.Random(65).shuffle(items)
    return items


def evaluate(db,items,old_max,rag_max):
    env={**dotenv_values(ROOT/".env"),**os.environ}
    key=env.get("OPENAI_API_KEY")
    model=env.get("MODEL_NAME") or "gpt-4o-mini"
    if not key or model!="gpt-4o-mini":
        raise SystemExit("Check configuration")
    cfg=dict(sha256=SHA,manifest=db.manifest,model=model,
             sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES})
    CACHE.mkdir(parents=True,exist_ok=True)
    path=CACHE/"conditions.json"
    if not path.exists():
        path.write_text(json.dumps(cfg),encoding="utf8")
    if json.loads(path.read_text(encoding="utf8"))!=cfg:
        raise SystemExit("Changed conditions")
    variants={"v1":(baseline_verify.verify,baseline_provider.OpenAIProvider(key,model)),
              "v2":(verify.verify,configured.OpenAIProvider(key,model))}
    results={"v1":[],"v2":[]}
    for index,item in enumerate(items):
        order=["v1","v2"] if index%2==0 else ["v2","v1"]
        for version in order:
            slot=CACHE/(version+"-"+item["id"])
            target=slot.with_suffix(".json")
            if target.exists():
                results[version].append(json.loads(target.read_text(encoding="utf8")))
                continue
            with slot.with_suffix(".lock").open("x"):
                pass
            fn,provider=variants[version]
            trace={}
            def tracked(payload):
                if trace:
                    raise RuntimeError("Only one request allowed")
                trace["input"]=payload
                try:
                    trace["output"]=provider(payload)
                except Exception as exc:
                    trace["failure"]=type(exc).__name__
                    raise
                return trace["output"]
            start=time.perf_counter()
            output=fn(item["text"],"unknown",db,tracked)
            ms=round((time.perf_counter()-start)*1000,4)
            checks={c["name"]:c["status"] for c in output["checks"]}
            error=",".join(k for k,v in checks.items() if v in ("failed","unavailable"))
            record=dict(id=item["id"],label=item["label"],prediction=output["risk"],checks=checks,
                        called=bool(trace),trace=trace,ms=ms,error=error)
            target.write_text(json.dumps(record,ensure_ascii=False),encoding="utf8")
            results[version].append(record)
            if trace.get("failure") or error not in ("","reflection"):
                raise SystemExit("Stopped: "+trace.get("failure",error))
    report=dict(conditions=cfg,completed=datetime.now(timezone.utc).isoformat(),
                max_vs_original=old_max,max_vs_rag=rag_max,groups={})
    for k,records in results.items():
        report["groups"][k]=dict(metrics=metrics(records),rows=records)
        print(k,metrics(records),sum(r["called"] for r in records))
    (HERE/"paired_models.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")


def main():
    items=rows()
    db=Knowledge(encoder=Encoder())
    if db.error:
        raise ValueError(db.error)
    matrix=db.encoder([r["text"] for r in items])
    reference=db.encoder([r["text"] for r in dataset()])
    old=float((matrix@reference.T).max())
    rag=float(db.index.search(matrix,1)[0].max())
    print("maximum cosine v1, RAG",old,rag,flush=True)
    if max(old,rag)>=.9:
        raise SystemExit("Review overlap")
    if sys.argv[1:]==["--live"]:
        evaluate(db,items,old,rag)


if __name__=="__main__":
    main()
