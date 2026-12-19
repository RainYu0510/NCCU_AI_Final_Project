"""Render paired comparisons offline. Never call a provider."""
from collections import Counter
from html import escape
import json
from .compare import HERE, SHA, rows
from .evaluate import metrics
from .report import prediction, reason, rejection, fmt


def build():
    data=json.loads((HERE/"paired_models.json").read_text(encoding="utf8"))
    cases=rows()
    assert data["conditions"]["sha256"]==SHA
    groups=data["groups"]
    labels={"v1":"舊版","v2":"新版"}
    results={}
    for key in labels:
        samples=groups[key]["rows"]
        assert [(x["id"],x["label"]) for x in samples]==[(c["id"],c["label"]) for c in cases]
        assert metrics(samples)==groups[key]["metrics"]
        results[key]={x["id"]:x for x in samples}
    count=sum(r["called"] for g in results.values() for r in g.values())
    assert count<=120
    m=[groups[k]["metrics"] for k in labels]
    doc=["""<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>先別匯！｜第二輪配對比較</title>
<style>
body{background:#f8f5ed;color:#25261f;font:16px/1.75 system-ui,sans-serif;max-width:1010px;padding:4%;margin:auto}
h1,h2{font-family:PMingLiU,serif;margin:.6em 0}h1{font-size:clamp(32px,5vw,58px);border-top:4px double;padding-top:15px}
h2{border-bottom:1px solid;padding-bottom:6px;margin-top:30px}b,.incorrect{color:#a33722}.correct{color:#235541}.unknown{color:#836122}
.bar{display:flex;height:24px}.bar i{background:#28634d}.bar i+i{background:#ac422b}.bar i+i+i{background:#d8d1c0}
.columns{display:grid;grid-template-columns:1fr 1fr;gap:22px}strong{font-size:20px}
summary,select{cursor:pointer}select{padding:8px;font:inherit;background:#fff}
details{padding:14px 0;border-bottom:1px solid #d5cebd}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;background:#eee9df;padding:10px}
table{border-collapse:collapse;width:100%;text-align:left}td,th{border-bottom:1px solid #cfcabf;padding:8px 4px}
@media(max-width:620px){.columns{display:block}body{font-size:14px}}
</style><b>校園生活誌　／　防詐實驗 02</b>
<h1>換一批題目，兩版一起測</h1>
<p>本輪 60 則自編情境，風險與正常各 30 則。每題交替由舊版或新版先跑。兩版皆用工具摘要與相同的案例索引。新版調整本機語境規則與模型引用指示，保留相同的證據驗證門檻。</p>
<h2>先看風險題</h2>"""]
    doc.append(f"<p><b>30 則風險情境中，舊版判出 {m[0]['TP']} 則，新版判出 {m[1]['TP']} 則。</b>新版另有 {m[1]['U_positive']} 則未判定、{m[1]['FN']} 則被判為未見訊號。整體正確率的上升來自正常題，不能解讀為防詐效果提升。</p>")
    doc.append("<table><tr><th>觀察階段</th><th>舊版</th><th>新版</th></tr>")
    for label,desc in [("risk","風險題出現本機提示"),("normal","正常題出現本機提示")]:
        vals=[sum(r["label"]==label and r["checks"]["red_flags"]=="match" for r in results[k].values()) for k in labels]
        doc.append(f"<tr><th>{desc}</th><td>{vals[0]}/30</td><td>{vals[1]}/30</td></tr>")
    doc.append("</table><p>本機提示是中間步驟，不算作系統最終判定。即使模型未判定，仍可顯示查證線索。</p>")
    doc+=["""<h2>判定分布</h2><p>綠色為正確，磚紅為錯誤，灰色為未判定。每列共 60 題。</p>"""]
    for k,label in labels.items():
        v=groups[k]["metrics"]
        n=[v["TP"]+v["TN"],v["FP"]+v["FN"],v["U_positive"]+v["U_negative"]]
        doc.append(f"<p><strong>{label}</strong>　正確 {n[0]}　錯誤 {n[1]}　未判定 {n[2]}</p>")
        doc.append('<div class="bar">'+''.join(f'<i style="flex:{x}"></i>' for x in n)+'</div>')
    doc.append("<h2>逐項比較</h2><table><tr><th>指標</th><th>舊版</th><th>新版</th></tr>")
    for key,name in [("accuracy","全題正確率（60 題）"),("recall","召回率（30 題風險）"),
                     ("false_alarm","誤報率（30 題正常）"),("unknown","未判定率（60 題）"),
                     ("answered_accuracy","只看有判定的正確率"),("TP","風險判對"),("TN","正常判對"),
                     ("FP","正常被誤報"),("FN","風險被判未見訊號"),("U_positive","風險未判定"),
                     ("U_negative","正常未判定"),("median_ms","中位延遲（毫秒）")]:
        def val(v):
            if key=="median_ms":
                return f"{v:.1f}"
            return str(v) if isinstance(v,int) else fmt(v)
        doc.append(f"<tr><td>{name}</td><td>{val(m[0][key])}</td><td>{val(m[1][key])}</td></tr>")
    doc.append("</table><p>未判定列入全題正確率的分母，不計為判對。只看有判定題目時，兩版的分母可能不同。</p>")
    pairs=Counter(tuple(prediction(results[k][c["id"]])[0] for k in labels) for c in cases)
    print("paired",pairs)
    states=dict(correct="正確",incorrect="錯誤",unknown="未判定")
    doc.append("<h2>同一題的判定變化</h2><table><tr><th>舊版 ↓ ／ 新版 →</th><th>正確</th><th>錯誤</th><th>未判定</th></tr>")
    for a,label in states.items():
        doc.append(f"<tr><th>{label}</th>"+''.join(f"<td>{pairs[a,b]}</td>" for b in states)+"</tr>")
    doc.append("</table><h2>未判定原因</h2>")
    for k,label in labels.items():
        reasons=Counter(rejection(r) if r["error"]=="reflection" else reason(r)
                        for r in results[k].values() if r["prediction"]=="unknown")
        print(k,reasons,"mistakes",[r["id"] for r in results[k].values() if prediction(r)[0]=="incorrect"])
        doc.append("<p><strong>"+label+"</strong>　"+("、".join(f"{r} {n} 題" for r,n in reasons.items()) or "無")+"</p>")
    doc.append(f"<p>本輪共送出 {count} 次 API 請求。模型設定 {escape(data['conditions']['model'])}。兩版皆禁止傳送原始文字。闢謠案例資料過舊，僅作背景。自編題庫不能代表實際受騙率；本次同時調整兩項設計，不能分別歸因。第一輪題目不同，請勿跨輪直接比較。</p>")
    doc.append("""<h2>檢視題目與模型輸出</h2>
<label>篩選 <select><option value="">全部</option><option value="incorrect">新版答錯</option><option value="unknown">新版未判定</option><option value="gain">新版才答對</option><option value="loss">舊版才答對</option></select></label> <span id="total">60 題</span>""")
    for c in sorted(cases,key=lambda x:x["id"]):
        rid=c["id"]
        a,b=[prediction(results[k][rid])[0] for k in labels]
        flag=b+(" gain" if a!="correct" and b=="correct" else " loss" if a=="correct" and b!="correct" else "")
        doc.append(f'<details data-flags="{flag}"><summary>{rid}　{escape(c["text"])}　<span class="{b}">{states[b]}</span></summary>')
        doc.append("<p>預期為"+("風險" if c["label"]=="risk" else "正常")+"，"+escape(c["rationale"])+"</p><div class=columns>")
        for k,label in labels.items():
            r=results[k][rid]
            cls,verdict=prediction(r)
            doc.append(f'<div><strong class="{cls}">{label}　{verdict}</strong><pre>'+escape(json.dumps(r["trace"],ensure_ascii=False,indent=2))+"</pre></div>")
        doc.append("</div></details>")
    doc.append("""<script>document.querySelector('select').onchange=e=>{
    let count=0;
    for(const d of document.querySelectorAll('details')){
      d.hidden=!d.dataset.flags.includes(e.target.value);if(!d.hidden)count++;
    }
    document.getElementById('total').textContent=count+' 題';
    }</script></html>""")
    (HERE/"phase65.html").write_text("\n".join(doc),encoding="utf8")


if __name__=="__main__":
    build()

