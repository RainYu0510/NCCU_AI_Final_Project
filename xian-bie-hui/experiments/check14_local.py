"""Run acceptance messages through the engine. Default: local rules only (no network).
--live uses the configured OpenAI model via .env (paid). Prints no raw message text."""
import json, sys, time
from app import create_app
from app.services.verify import verify
from experiments.check14_cases import SUSPICIOUS, NORMAL, PAIRS, EXTRA

def main():
    live = "--live" in sys.argv
    app = create_app(dict(TESTING=True))
    from app.rag.retrieval import Knowledge
    k = Knowledge()
    provider = None
    if live:
        from app.providers.configured import OpenAIProvider
        provider = OpenAIProvider(app.config["OPENAI_API_KEY"], app.config["MODEL_NAME"])
    rows = []
    groups = [("可疑", i+1, t) for i, t in enumerate(SUSPICIOUS)] + \
             [("正常", i+1, t) for i, t in enumerate(NORMAL)] + \
             [(f"配對{j+1}{'否定' if n==0 else '肯定'}", j+1, p[n]) for j, p in enumerate(PAIRS) for n in (0, 1)] + \
             [("補充" + g, i+1, t) for i, (g, t) in enumerate(EXTRA)]
    for group, no, text in groups:
        start = time.perf_counter()
        r = verify(text, "not_paid", k, provider)
        rows.append(dict(group=group, no=no, risk=r["risk"], ai=r["ai"]["status"],
                         local=[x["label"] for x in r["reasons"] if x["source"] == "local"],
                         ai_quotes=[x["quote"] for x in r["reasons"] if x["source"] == "ai"],
                         masked=r["masked"], seconds=round(time.perf_counter()-start, 2)))
        print(json.dumps(rows[-1], ensure_ascii=False))
    out = "instance/check14-v2-" + ("live" if live else "local") + ".json"
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
