"""Local notices are independent of the AI verdict."""
import re
import unicodedata

JOB = re.compile(r"面試|應徵|求職|兼職|打工|錄取|就職|入職|招募|報到")
FEE = re.compile(r"(?:先|預先|須|需|得|要|要求|請|必須|被要求)(?:先|預先)?(?:繳交|繳納|支付|交付|繳|付|交|匯|轉帳).{0,10}?(?:保證金|押金|培訓費|材料費|手續費|費用|入職費|元|款)")
NEGATED = re.compile(r"(?:不用|無需|無須|不必|不需|不要|請勿|切勿|不應|不可|不會|沒有|未曾|拒絕|禁止|免|不)[^，。；！？]{0,8}$")


def notice(text, evidence):
    for clause in re.split(r"[。；！？\n]",unicodedata.normalize("NFKC",text)):
        if JOB.search(clause):
            for match in FEE.finditer(clause):
                if not NEGATED.search(clause[:match.start()]):
                    return dict(title="求職收費警示｜先別付款",
                                detail="訊息提到求職時先繳費。請先向學校職涯中心或自行查到的雇主官方管道核實。")
    if any(e["source_id"]=="176455" for e in evidence):
        return dict(title="網域曾被列管｜先別操作",detail="這是歷史清單命中，請另外查證目前狀態。")
    if any(e["source_id"]=="domain_format" or e["id"].startswith("context:") or
           e["excerpt"]=="涉及螢幕分享或遠端控制" for e in evidence):
        return dict(title="有可疑線索｜先暫停操作",detail="請先核對對方身分與要求，再決定下一步。")
    return None
