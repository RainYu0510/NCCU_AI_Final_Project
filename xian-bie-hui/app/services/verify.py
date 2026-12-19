import re
import unicodedata
from app.providers.configured import Assessment
from .context import enrich

SENSITIVE = re.compile(r"密碼|驗證碼|身分證|身份證|卡號|帳號|金鑰|password|otp|bearer|sk-|@|(?:\d[\s-]*){6}", re.I)
DIRECT = ("check_165", "domain_format", "red_flags")


def reflect(candidate, direct):
    parsed = Assessment.model_validate(candidate)
    if parsed.risk == "unknown" and not parsed.findings:
        return "unknown", []
    if parsed.risk == "unknown" or not parsed.findings:
        raise ValueError
    refs = {c.evidence_id: c.quote for c in parsed.findings}
    if len(refs) != len(parsed.findings) or refs != {e["id"]: e["excerpt"] for e in direct}:
        raise ValueError
    high = any(key.startswith("check_165:") for key in refs) or {"付款相關詞", "時間壓力"} <= set(refs.values())
    expected = "high" if high else "no_obvious_risk" if "screen:0" in refs else "caution"
    if parsed.risk != expected:
        raise ValueError
    return parsed.risk, [dict(id=f"f{i}", summary=value, evidence_ids=[key])
                         for i, (key, value) in enumerate(refs.items())]


def actions(risk, payment):
    cards = []
    if payment == "already_paid":
        cards.append(("bank", "立即透過官方管道聯絡銀行並保留交易紀錄。"))
    if risk != "no_obvious_risk":
        cards.append(("pause", "先暫停操作，不再付款或提供驗證資訊。"))
    cards.append(("verify", "自行查找官方聯絡管道確認，勿使用訊息內提供的聯絡方式。"))
    if payment == "already_paid" or risk == "high":
        cards.append(("consult", "可撥打 165 反詐騙諮詢專線。"))
    return [dict(id=k, text=v) for k, v in cards]


def verify(text, payment, knowledge, provider):
    tools = enrich(text, knowledge.run(text))
    meta = knowledge.manifest or {}
    checks = [dict(name=t["name"], status=t["status"]) for t in tools]
    evidence = [e for t in tools for e in t["evidence"]]
    direct = [e for t in tools if t["name"] in DIRECT for e in t["evidence"]]
    limits = ["查無命中不代表安全，相似案例不能證明是同一事件。"]
    if any(t["status"] == "stale" for t in tools):
        limits.append("部分資料過舊或日期未知，僅供歷史參考。")
    risk, findings = "unknown", []
    llm, reflection = "skipped", "skipped"
    if SENSITIVE.search(unicodedata.normalize("NFKC", text)):
        limits.append("偵測到可能的敏感資訊，未呼叫外部模型。")
    elif any(t["status"] in ("failed", "unavailable") for t in tools):
        limits.append("網址解析失敗或查證資料無法使用。")
    elif tools[1]["status"] == "stale" and not tools[1]["evidence"]:
        limits.append("網域清單過期，無法依未命中結果判斷。")
    elif not provider:
        llm = "unavailable"
        limits.append("尚未設定模型。")
    elif len(direct) > 8:
        limits.append("訊號過多，請分次查證。")
    else:
        if not direct:
            direct = [dict(id="screen:0", kind="tool", source_id="screen",
                           excerpt="本次規則檢查未發現明顯訊號", source_date=None, source_page=None)]
            evidence.extend(direct)
        payload = [dict(id=e["id"], excerpt=e["excerpt"]) for e in direct]
        from app.rag.ingestion import summary
        payload.extend(dict(id=e["id"], excerpt=summary(e["excerpt"]))
                       for e in evidence if e["kind"] == "case" and re.fullmatch(r"case:38262-[a-f0-9]{20}", e["id"]))
        try:
            candidate = provider(payload)
        except Exception:
            llm = "unavailable"
            limits.append("模型未能完成分析。")
        else:
            llm = "ok"
            try:
                risk, findings = reflect(candidate, direct)
                reflection = "ok"
                if risk == "unknown":
                    limits.append("模型認為證據不足，無法判定。")
            except (TypeError, ValueError):
                reflection = "failed"
                limits.append("模型結論未通過證據查核。")
    checks.extend([dict(name="llm", status=llm), dict(name="reflection", status=reflection)])
    return dict(risk=risk, status="degraded" if risk == "unknown" or len(limits)>1 else "complete",
                evidence=evidence, findings=findings, checks=checks, limitations=limits,
                actions=actions(risk, payment),
                data=dict(domain_list_as_of=meta.get("domains", {}).get("data_as_of"),
                          cases_as_of=meta.get("cases", {}).get("data_as_of")))


