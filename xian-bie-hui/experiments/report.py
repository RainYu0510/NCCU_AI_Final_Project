"""Rebuild the local result viewer without calling any API."""
import json
from collections import Counter
from html import escape
from .evaluate import HERE, SHA, dataset, metrics

data=json.loads((HERE/"live.json").read_text(encoding="utf8"))
cases=dataset()
assert data["sha256"]==SHA
groups=data["groups"]
labels={"rules":"純規則","llm":"純 LLM","full":"完整系統"}
rows={}
for key in labels:
    records=groups[key]["rows"]
    assert [(r["id"],r["label"]) for r in records]==[(c["id"],c["label"]) for c in cases]
    assert metrics(records)==groups[key]["metrics"]
    rows[key]={r["id"]:r for r in records}

def reason(r):
    if r["checks"].get("llm")=="skipped":
        return "本機攔截"
    if r["error"]=="reflection":
        return "證據驗證未通過"
    if r["error"]:
        return "執行錯誤"
    return "模型棄答" if r["prediction"]=="unknown" else "已判定"

def rejection(r):
    out=r["trace"]["output"]
    direct={v["id"]:v["excerpt"] for v in r["trace"]["input"] if not v["id"].startswith("case:")}
    quotes={v["evidence_id"]:v["quote"] for v in out["findings"]}
    if not out["findings"]:
        return "未附引用"
    if quotes!=direct or len(quotes)!=len(out["findings"]):
        return "引文或編號不一致"
    return "風險等級與規則不符"


def fmt(v):
    return "—" if v is None else f"{v:.1%}"

def prediction(r):
    p=r["prediction"]
    if p=="unknown":
        return "unknown",reason(r)
    right=(p in ("high","caution"))==(r["label"]=="risk")
    return "correct" if right else "incorrect",{"high":"高風險","caution":"可疑","no_obvious_risk":"未見訊號"}[p]

def write():
    doc=["""<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>先別匯！｜查證實驗</title>
<style>
body{background:#f7f4eb;color:#28251e;font:16px/1.7 system-ui,sans-serif;margin:4% auto;padding:0 4%;max-width:1080px}
h1,h2{font-family:PMingLiU,serif}h1{border-top:4px double;padding-top:18px;font-size:clamp(32px,5vw,56px);margin:8px 0}
h2{margin-top:32px;border-bottom:1px solid;padding-bottom:6px}
b,.incorrect{color:#a72e1e}.correct{color:#18623d}.unknown{color:#77590b}
.bar{display:flex;height:20px;background:#d6cfc2}.bar i{background:#216549}.bar i+i{background:#ae3929}.bar i+i+i{background:#d6cfc2}
table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:left}
td,th{padding:10px;border-bottom:1px solid #c8c3b6}
.scroll{overflow:auto}summary,select{cursor:pointer}select{padding:8px;font:inherit;background:#fffef9}
details{padding:14px 0;border-bottom:1px solid #ccc6b7}pre{padding:14px;background:#eeeadf;white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}
@media print{select,details:not([open]){display:none}body{font-size:12px}td,th{padding:4px}}
</style>
<b>校園生活誌　／　防詐專題　 ·　實驗紀錄</b>
<h1>同樣 60 題，三種查證方式</h1>
<p>30 則風險情境，30 則正常情境。以下為專案自編虛構案例的單次實驗，不代表真實世界辨識率。</p>
<h2>判定分布</h2><p>綠色為正確，磚紅為錯誤，灰色為未判定。每列分母均為 60。</p>"""]
    for key,name in labels.items():
        m=groups[key]["metrics"]
        counts=[m["TP"]+m["TN"],m["FP"]+m["FN"],m["U_positive"]+m["U_negative"]]
        doc.append(f"<p><strong>{name}</strong>　正確 {counts[0]}　錯誤 {counts[1]}　未判定 {counts[2]}</p>")
        doc.append('<div class="bar">'+''.join(f'<i style="width:{v/60*100}%"></i>' for v in counts)+'</div>')
    doc.append('<h2>查證表現</h2><div class="scroll"><table><tr><th>組別</th><th>全題正確率</th><th>召回率</th><th>誤報率</th><th>未判定率</th><th>有判定正確率</th><th>中位毫秒</th></tr>')
    for k,name in labels.items():
        m=groups[k]["metrics"]
        doc.append(f"<tr><th>{name}</th>"+''.join(f"<td>{fmt(m[x])}</td>" for x in ["accuracy","recall","false_alarm","unknown","answered_accuracy"])+f'<td>{m["median_ms"]:.3f}</td></tr>')
    doc.append('</table></div><p>召回率與誤報率各以 30 題為分母。全題正確率將未判定計為未答對。有判定正確率只看明確作答的子集。</p>')
    doc.append('<div class="scroll"><table><tr><th>組別</th><th>真陽性</th><th>假陽性</th><th>真陰性</th><th>假陰性</th><th>風險未判</th><th>正常未判</th></tr>')
    for k,name in labels.items():
        doc.append(f"<tr><th>{name}</th>"+''.join(f'<td>{groups[k]["metrics"][x]}</td>' for x in ("TP","FP","TN","FN","U_positive","U_negative"))+"</tr>")
    doc.append("</table></div><h2>如何解讀</h2>")
    why=Counter(reason(r) for r in rows["full"].values())
    doc.append("<p>完整系統　"+"、".join(f"{k} {n} 題" for k,n in why.items())+"。</p>")
    rejects=Counter(rejection(r) for r in rows["full"].values() if r["error"]=="reflection")
    if rejects:
        doc.append("<p>證據驗證拒絕原因　"+"、".join(f"{k} {n} 題" for k,n in rejects.items())+"。這些是模型回覆被攔下，不是 API 連線失敗。</p>")
    doc.append("<p>純模型看完整虛構情境，完整系統僅看本機規則與案例主題摘要，並由程式限制可接受的結論。無直接訊號時，摘要不帶原始語境。各組差異不能歸因於單一模組。闢謠案例最新日期為 "+escape(data["manifest"]["cases"]["data_as_of"])+"，已有過期提示。</p>")
    doc.append("<p>模型設定 "+escape(data["model"])+"　·　正式請求 "+str(sum(r["called"] for group in rows.values() for r in group.values()))+" 次　·　開始時間 "+escape(data["created"])+"。時間含模型請求，不含初始索引載入。</p>")
    doc.append('<h2>逐題對照</h2><label>顯示 <select id="filter"><option value="">全部題目</option><option value="incorrect">完整系統答錯</option><option value="unknown">完整系統未判定</option><option value="diff">三組結果不同</option></select></label>')
    for c in sorted(cases,key=lambda c:c["id"]):
        key=c["id"]
        answers=[prediction(rows[k][key]) for k in labels]
        flags=answers[-1][0]+(" diff" if len(set(answers))>1 else "")
        doc.append(f'<details data-flags="{flags}"><summary>{key}　{escape(c["text"])}</summary>')
        doc.append("<p>預期為"+("風險" if c["label"]=="risk" else "正常")+"，"+escape(c["rationale"])+"。</p>")
        for name,(cls,label) in zip(labels.values(),answers):
            doc.append(f'<div class="{cls}">{name}　{label}</div>')
        traces={labels[k]:rows[k][key]["trace"] for k in ("llm","full")}
        doc.append("<pre>"+escape(json.dumps(traces,ensure_ascii=False,indent=2))+"</pre></details>")
    doc.append("""<script>document.querySelector('select').onchange=e=>document.querySelectorAll('details').forEach(d=>d.hidden=!d.dataset.flags.includes(e.target.value))</script></html>""")
    (HERE/"report.html").write_text("\n".join(doc),encoding="utf8")

if __name__=="__main__":
    write()

