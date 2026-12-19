"""Use local concepts only. Never return or send the learner's free text."""
import re
import unicodedata
from app.providers.coach import choose
from .verify import SENSITIVE

TOPICS = {
    "rent": "租屋|租房|房東|房租|租約|看房|出租",
    "job": "求職|打工|兼職|應徵|面試|招募|徵才",
    "tickets": "購票|買票|售票|票券|門票|演唱會|轉讓票",
    "support": "客服|退款|退費|解除分期",
}

PROMPTS = {
    "rent": ("授權|出租權|房東|所有權", "如何確認對方有權出租這間房？", "只看證件照片，還缺了哪些出租權證明？"),
    "job": ("職涯|雇主|登記|公司", "你能從哪裡獨立核對雇主和職缺？", "即使公司真實存在，你會怎麼確認招募者的身分？"),
    "tickets": ("主辦|售票|轉讓|票務", "你會去哪裡確認票券能否轉讓？", "兩個人拿到相同的票券截圖，怎麼確認入場資格？"),
    "support": ("官網|官方|自行|掛斷|訂單", "你會如何自行找到可信的客服管道？", "如果來電者知道你的訂單內容，還需要查證什麼？"),
}


def topic(text):
    normalized = unicodedata.normalize("NFKC", text)
    if SENSITIVE.search(normalized):
        return None
    hits = [k for k,v in TOPICS.items() if re.search(v, normalized)]
    return hits[0] if len(hits)==1 else None


def question(result):
    if not result["action_correct"]:
        return "如果再遇到這個情境，你會先做哪一步？為什麼？"
    if result["missed_signal_ids"]:
        return "剛才漏掉的訊號可能帶來什麼風險？你會怎麼查證？"
    if result["extra_signal_ids"]:
        return "哪些細節只是背景？還要看到什麼才能判斷風險？"
    return "如果對方提供看似可信的證明，你還會怎麼獨立查證？"


def guide(app, category, reason):
    pattern, basic, advanced = PROMPTS[category]
    normalized = unicodedata.normalize("NFKC",reason)
    if SENSITIVE.search(normalized):
        return dict(mode="fallback",text="請移除個資與驗證資訊，只描述查證方式。",question=basic)
    # Keywords choose a discussion topic, never a correctness verdict.
    mentioned = bool(re.search(pattern,normalized))
    options = {"success":advanced} if mentioned else {"missed":basic}
    options["action"] = "假如對方催你立即決定，你可以如何暫停並重新查證？"
    mode, focus = "fallback", next(iter(options))
    try:
        selected = choose(app,category,options.copy())
        if selected in options:
            mode, focus = "ai", selected
    except Exception:
        pass
    summary = "你提到了與核對來源相關的詞，接著想想證明是否充分。" if mentioned else "試著補充一個不依賴對方提供資訊的查證管道。"
    return dict(mode=mode,text=summary,question=options[focus])
