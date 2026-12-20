"""Verify engine 2.0.

1. Mask personal values locally (privacy.mask). The masked message, never the
   original, is the only free text that may reach the model.
2. Local tools and rules flag dangerous behaviour and quote the sentence.
   Their verdict is a floor: an AI failure or a softer AI answer cannot remove it.
3. The model reads the whole masked message and must quote it verbatim.
   Reflection drops quotes that are not in the message and unsafe explanations.
4. The combined risk is the higher of the local floor and the checked AI verdict.
"""
import re
from app.providers.configured import Assessment
from .context import SIGNALS
from .privacy import mask
from .signals import ADVICE, LEVEL, MASKED, active_text, normalize, scan

# Still used by training reflection inputs, which are never sent with personal values.
SENSITIVE = re.compile(r"密碼|驗證碼|身分證|身份證|卡號|帳號|金鑰|password|otp|bearer|sk-|@|(?:\d[\s-]*){6}", re.I)
# AI explanations may describe a tactic, never point somewhere or tell the user to act.
UNSAFE_OUTPUT = re.compile(
    r"https?://|hxxp|www\.|[a-z0-9-]+\.[a-z]{2,}|@|\d[\d\s-]{5,}|line\s*id"
    r"|\[(?:帳號|電話|網址|遮蔽網址|通訊帳號|電子郵件|代碼|驗證碼|密碼|卡號)\]"
    r"|請.{0,3}(?:改|立即|先|直接|馬上)?.{0,2}(?:加|匯|轉|撥|打|聯絡|點|付|繳|提供)", re.I)
# Words that make a "nothing suspicious" verdict implausible when no local rule explains them.
MONEY_OR_LINK = re.compile(
    r"匯|轉帳|轉入|付款|繳|儲值|入金|訂金|押金|保證金|帳戶|提款卡|存摺|驗證碼|密碼|ATM|連結|點擊|點此"
    r"|\[(?:網址|遮蔽網址|通訊帳號|帳號)\]", re.I)
TITLES = {
    "high": ("高風險", "先別付款、轉帳或提供任何資料。"),
    "caution": ("提高警覺", "有可疑之處，先查證再行動。"),
    "no_obvious_risk": ("未發現明顯風險", "仍請自行確認對方身分與要求。"),
    "unknown": ("無法判定", "資訊不足，請補充對方要求你做什麼，或先自行查證。"),
}
TOOL_REASONS = {
    "check_165": ("high", "網址網域曾列於 165 停止解析清單"),
    "domain_format": ("caution", "網址格式異常（含使用者資訊、國際化網域或無法解析）"),
}


def _squash(text):
    return re.sub(r"\s+", "", text)


def local_reasons(masked, tools):
    reasons = []
    for rule, quote in scan(masked):
        reasons.append(dict(source="local", level=rule.level, label=rule.reason,
                            quote=quote, explanation="", topic=rule.topic))
    seen = {r["label"] for r in reasons}
    for label, pattern in SIGNALS:
        if label in seen or label in ("代收款項或出借帳戶", "異常報酬承諾"):
            continue
        for part in re.split(r"[，。！？；,;!?\n]", masked):
            if re.search(pattern, active_text(part)):
                reasons.append(dict(source="local", level="caution", label=label,
                                    quote=part.strip()[:90], explanation="", topic="other"))
                break
    for tool in tools:
        if tool["name"] in TOOL_REASONS and tool["evidence"]:
            level, label = TOOL_REASONS[tool["name"]]
            reasons.append(dict(source="local", level=level, label=label, quote="",
                                explanation="", topic="other"))
    return reasons


def reflect(candidate, masked):
    """Validate a model answer. Returns (risk, topic, reasons) or raises ValueError."""
    parsed = Assessment.model_validate(candidate)
    body = _squash(masked)
    kept, seen = [], set()
    for r in parsed.reasons[:4]:
        quote, why = r.quote.strip().strip("「」\"'"), r.explanation.strip()
        if (len(_squash(quote)) < 4 or len(quote) > 60 or _squash(quote) not in body
                or not why or len(why) > 80 or UNSAFE_OUTPUT.search(why)
                or _squash(quote) in seen):
            continue
        seen.add(_squash(quote))
        kept.append(dict(source="ai", level=parsed.risk, label="", quote=quote,
                         explanation=why, topic=parsed.topic))
    if parsed.risk == "unknown":
        return "unknown", parsed.topic, []
    if not kept:
        raise ValueError("no verifiable quotes")
    return parsed.risk, parsed.topic, kept


def actions(risk, payment, topic="other"):
    cards = []
    if payment == "already_paid":
        cards.append(("bank", "立即透過官方管道聯絡銀行並保留交易紀錄。"))
    if risk != "no_obvious_risk":
        cards.append(("pause", "先暫停操作，不再付款或提供驗證資訊。"))
    cards.append(("verify", ADVICE.get(topic, ADVICE["other"])))
    if payment == "already_paid" or risk == "high":
        cards.append(("consult", "可撥打 165 反詐騙諮詢專線。"))
    return [dict(id=k, text=v) for k, v in cards]


def _tools(text, knowledge):
    from app.tools.checks import check
    try:
        tools = knowledge.run(text)
        return tools, knowledge.manifest or {}
    except Exception:
        return check(text, None) + [dict(name="rag", status="unavailable", evidence=[])], {}


def _summary(risk, local, ai_state, ai_risk):
    count = sum(1 for r in local if r["level"] != "no_obvious_risk")
    parts = []
    if count:
        parts.append(f"本機規則辨識到 {count} 項可疑行為")
    else:
        parts.append("本機規則沒有找到已知的危險行為")
    if ai_state == "ok" and ai_risk:
        parts.append("AI 閱讀遮蔽後全文，判斷為「" + TITLES[ai_risk][0] + "」")
        if local and LEVEL.get(ai_risk, -1) < max(LEVEL[r["level"]] for r in local):
            parts.append("本機警示優先保留")
    elif ai_state == "unknown":
        parts.append("AI 認為資訊不足")
    else:
        parts.append("這次沒有 AI 參與判斷")
    return "，".join(parts) + "。"


def verify(text, payment, knowledge, provider):
    from app.rag.ingestion import summary
    text = normalize(text)
    masked, kinds = mask(text)
    tools, meta = _tools(text, knowledge)
    # Rule-level red flags are recomputed on masked text; the URL tools keep the raw text locally.
    local = local_reasons(masked, tools)
    checks = [dict(name=t["name"], status=t["status"]) for t in tools]
    evidence = [e for t in tools for e in t["evidence"] if t["name"] in ("check_165", "domain_format", "rag")]
    limits = ["查無命中不代表安全，相似案例不能證明是同一事件。"]
    stale = [t["name"] for t in tools if t["status"] == "stale"]
    if stale:
        limits.append("、".join("闢謠案例" if k == "rag" else "網域清單" for k in stale)
                      + "日期過舊或未知，僅供歷史參考。")
    if MASKED.search(text):
        limits.append("訊息含刻意遮蔽的網址，系統只標記、不還原也不連線查訪。")
    if kinds:
        limits.append("已在本機把" + "、".join(kinds) + "換成標記，AI 只看到遮蔽後內容。")

    floor = max((LEVEL[r["level"]] for r in local), default=-1)
    ai_state, ai_risk, ai_reasons = "skipped", None, []
    topic = next((r["topic"] for r in local if r["topic"] != "other"), "other")
    llm = reflection = "skipped"
    if not provider:
        ai_state = llm = "unavailable"
        limits.append("AI 未啟用，僅做本機檢查。")
    else:
        payload = dict(
            message=masked[:2000],
            local_findings=[dict(level=r["level"], label=r["label"], quote=r["quote"]) for r in local],
            cases=[] if "rag" in stale else [summary(e["excerpt"]) for e in evidence
                   if e.get("kind") == "case" and re.fullmatch(r"case:38262-[a-f0-9]{20}", e["id"])])
        try:
            candidate = provider(payload)
        except Exception:
            ai_state = llm = "unavailable"
            limits.append("AI 未能完成分析，保留本機檢查結果。")
        else:
            llm = "ok"
            try:
                ai_risk, ai_topic, ai_reasons = reflect(candidate, masked)
            except (TypeError, ValueError):
                ai_state = reflection = "failed"
                limits.append("AI 引用的內容無法在原文中核對，未採用 AI 結論。")
            else:
                reflection = "ok"
                ai_state = "unknown" if ai_risk == "unknown" else "ok"
                if ai_state == "ok" and ai_topic != "other" and topic == "other":
                    topic = ai_topic

    level = floor
    if ai_state == "ok":
        ai_level = LEVEL[ai_risk]
        # Without any local signal, a single quote is not enough for "high".
        if floor < 0 and ai_level == 2 and len(ai_reasons) < 2:
            ai_level = 1
        level = max(floor, ai_level)
    risk = {2: "high", 1: "caution", 0: "no_obvious_risk"}.get(level, "unknown")

    url_unchecked = "遮蔽網址" in kinds or (
        tools[0]["evidence"] and tools[1]["status"] not in ("match", "no_match"))
    if risk == "no_obvious_risk" and (url_unchecked or any(
            t["status"] in ("failed", "unavailable") for t in tools if t["name"] != "rag")):
        risk = "unknown"
        limits.append("訊息中的網址無法以最新清單確認，不給出低風險結論。")
    elif risk == "no_obvious_risk" and MONEY_OR_LINK.search(active_text(masked)):
        # Text inside the message could talk the model into "fine"; money or links need a local reason too.
        risk = "unknown"
        limits.append("訊息提到金錢、帳戶或連結，本機規則無法確認是否正常，不給出低風險結論。")

    reasons = []
    for r in local:
        same = next((x for x in reasons if r["quote"] and x["quote"] == r["quote"]), None)
        if same:  # one quoted sentence, several rules: show it once
            same["label"] += "；" + r["label"]
            same["level"] = max(same["level"], r["level"], key=LEVEL.get)
        else:
            reasons.append(dict(r))
    if ai_state == "ok":
        reasons += ai_reasons
    for r in reasons:
        r.pop("topic", None)
    findings = [dict(id=f"f{i}", summary=r["label"] or r["explanation"], quote=r["quote"],
                     source=r["source"], evidence_ids=[]) for i, r in enumerate(reasons)]
    title, hint = TITLES[risk]
    checks.extend([dict(name="llm", status=llm), dict(name="reflection", status=reflection)])
    return dict(
        risk=risk,
        status="complete" if ai_state == "ok" else "degraded",
        verdict=dict(title=title, hint=hint, summary=_summary(risk, local, ai_state, ai_risk)),
        reasons=reasons,
        ai=dict(used=ai_state == "ok", status=ai_state,
                note={"ok": "AI 已閱讀遮蔽後全文並參與綜合判斷。",
                      "unknown": "AI 已閱讀遮蔽後全文，但認為資訊不足，結論以本機規則為準。",
                      "failed": "AI 回覆未通過引用核對，未採用，結論以本機規則為準。",
                      "unavailable": "AI 這次沒有參與，結論只來自本機規則。",
                      "skipped": "AI 這次沒有參與，結論只來自本機規則。"}[ai_state]),
        masked=kinds,
        evidence=evidence, findings=findings, checks=checks, limitations=limits,
        actions=actions(risk, payment, topic),
        data=dict(domain_list_as_of=meta.get("domains", {}).get("data_as_of"),
                  cases_as_of=meta.get("cases", {}).get("data_as_of")))
