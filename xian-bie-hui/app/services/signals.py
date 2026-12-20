"""Local rule engine. Runs on masked text and quotes the sentence that triggered a rule.

Rules describe dangerous *behaviour* (pay first, hand over a bank card, forward
parcels...). Protective clauses such as 「不用先儲值」 are removed before
matching, so negated sentences do not raise a warning.
"""
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Pattern:
    topic: str
    reason: str
    groups: tuple[str, ...]
    level: str = "high"


ADVICE = {
    "rent": "自行核對屋主與出租授權，實地看屋並確認契約後再決定。",
    "job": "透過學校職涯中心或公司公開電話確認職缺、收費與工作內容。",
    "support": "自行開啟原平台的訂單或聯絡官方客服，別用訊息中的連結和電話。",
    "tickets": "回到原售票平台確認票券與轉讓規定。",
    "shopping": "回到原購物或拍賣平台查看訂單，交易只在平台內完成。",
    "investment": "投資前查詢金管會核准名單，不相信保證獲利。",
    "other": "自行查找官方聯絡管道確認，勿使用訊息內提供的聯絡方式。",
}
PAY = r"訂金|定金|押金|保證金|先轉|先付|先匯|先繳|預付"
MONEY = r"入金|匯款|(?<!薪)轉帳|轉入|付款|繳費|繳交|先匯|先轉|先付|訂金|定金|押金|保證金|儲值"
PRESS = (r"搶手|只剩|限時|馬上|立即|立刻|盡快|儘快|今天內|最後機會|逾時|名額.{0,4}釋出|"
         r"[幾多數一二三四五六七八九十\d]+組.{0,5}(?:看|約)|快沒了|否則.{0,5}(?:取消|讓給|停權|凍結)")
LINK = r"連結|網址|點擊|點此|點選|掃碼|\[網址\]|\[遮蔽網址\]"
CONTACT = r"加.{0,6}(?:LINE|賴|客服|好友)|私訊|聯繫.{0,4}客服|轉接|\[通訊帳號\]"
RULEBOOK = (
    Pattern("rent", "以房源或名額有限催促先付費", (r"房東|租屋|社宅|看房|看屋|房源|套房|房子", PRESS, PAY)),
    Pattern("rent", "看房或核對出租權前就要求付款", (r"沒.{0,4}(?:帶看|看房|看屋)|不能帶看|無法帶看|未看|看房前|看屋前|寄.{0,6}鑰匙|鑰匙.{0,10}寄", PAY + r"|運費")),
    Pattern("rent", "以證件照片取信並要求先付訂金", (r"身分證|身份證|證件", r"拍|傳|給你看", r"訂金|定金|押金|先匯|先轉")),
    Pattern("rent", "要求先付訂金保留房源", (r"保留|留房", r"訂金|定金|押金", r"先轉|先付|先匯|預付")),
    Pattern("tickets", "要求私下預付票款或訂金", (r"門票|票券|讓票|演唱會", r"先匯|先付|先轉|私下轉帳")),
    Pattern("job", "工作要求交出存摺、卡片或帳戶", (r"提供|寄出|交出|上繳|借用|出借|交付|寄送|租用", r"提款卡|金融卡|存摺正本|網銀(?:帳密|密碼)|印章")),
    Pattern("job", "工作任務要求先墊款或儲值", (r"任務|佣金|按讚|刷單|接單|兼職|返利|回饋金", r"儲值|充值|墊付|墊款|入金|解鎖費|先付款")),
    Pattern("job", "工作要求轉寄包裹或代交貨款", (r"代收|包裹|代領|收件", r"轉寄|轉交|貨款.{0,6}交給|代轉", r"每件|專員|指示|兼職|工作|薪資")),
    Pattern("job", "上工前要求先繳費", (r"報到|職缺|面試|兼職|上工|求職|錄取|入職|應徵", r"先繳|先交|先付|先匯|需繳|須繳|要求付款|預繳|要繳", r"保證金|押金|費|元|款")),
    Pattern("support", "以取消扣款為由要求操作 ATM 或轉帳", (r"解除|取消|退款|退費|止付", r"ATM|提款機|轉帳|網銀", r"扣款|分期|解除代碼|解除設定")),
    Pattern("support", "以扣款或非本人交易引導點連結或另加客服", (r"扣款|分期|非本人|誤設|誤訂|自動續費|升級", r"取消|解除|非本人|錯誤|誤設|重複", LINK + "|" + CONTACT)),
    Pattern("shopping", "以交易失敗要求賣家另做金流驗證", (r"無法下單|無法購買|不能下單|交易失敗|未開通|凍結", r"金流驗證|保障協議|賣家認證|開通金流|簽署")),
    Pattern("support", "要求提供驗證碼、密碼或遠端操作", (r"要求|請你|請提供|請把|提供|交出|告訴我|輸入|開啟|開|給我", r"驗證碼|密碼|遠端控制|共享螢幕|螢幕分享|分享螢幕|AnyDesk|TeamViewer")),
    Pattern("other", "以時間壓力催促付款", (PRESS, MONEY)),
    Pattern("other", "以中獎或領獎為由要求先付費", (r"中獎|抽中|得獎|領獎|贈品|免費送", r"運費|手續費|稅金|保證金|先付|先繳|匯款|轉帳")),
    Pattern("other", "自稱親友換號碼後借錢或要求匯款", (r"換.{0,3}(?:號碼|手機|門號|LINE)|新號碼|新的LINE", r"借|周轉|週轉|匯|轉帳|急需")),
    Pattern("job", "高報酬或低門檻徵才，引導私下聯絡", (r"徵|在家工作|打字員|兼職|求職|打工|工作", r"日領|高薪|免經驗|日結|輕鬆|月領", CONTACT), "caution"),
    Pattern("other", "用連結或通訊帳號要求付款、登入或驗證", (LINK + "|" + CONTACT, r"付款|繳費|登入|驗證|確認訂單|運費|押金|取消|解除"), "caution"),
    Pattern("other", "阻止你查證或要求保密", (r"拒絕.{0,8}(?:見面|視訊|通話|出示)|不要告訴|別告訴|保密|不准.{0,6}(?:問|查|聯絡)",), "caution"),
    Pattern("investment", "承諾保證獲利或零風險", (r"保證獲利|穩賺|零風險|保證回本|保證高薪|不會虧",), "caution"),
    Pattern("other", "代收款項或出借帳戶", (r"代收.{0,8}(?:錢|款)|出借.{0,6}帳戶|借用.{0,6}帳戶|租.{0,4}帳戶",), "high"),
    Pattern("other", "要求離開官方平台交易", (r"(?:避開|繞過|離開|不要用|不用透過).{0,8}(?:官方|平台|平臺|售票|蝦皮|網站)|私下(?:交易|轉帳|匯款)",), "caution"),
)
# Negation only counts when it is followed by the action it negates, so
# 「不用擔心，先轉訂金」 keeps its demand while 「不用先儲值」 does not.
NEG = re.compile(r"請勿|切勿|不要(?!轉告|告訴)|別再|禁止|無須|不用|無需|不需|不必|不應|不可(?:以)?|不私下|不會")
NEG_ACTION = re.compile(r"(?:(?:把|向|在|到|去|透過|以|用|依).{0,6}?)?(?:任何|再|隨意|輕易|立即|馬上)?(?:先|預先)?"
                        r"(?:付|繳|匯|轉|儲值|充值|墊|提供|交|給|點|加|操作|開啟|分享|收|要求|要你|請你|請您|叫你|拍|寄|下載|輸入|告訴|透露|出借|借)")
# Always protective: the phrase itself states that nothing is required.
NEG_ALWAYS = re.compile(r"免繳|不收(?:取)?(?:任何)?費|拒絕(?:交|付|提供|轉)|沒有要求|不會.{0,8}(?:要求|要你|請你|請您|叫你)")
# A warning about a thing (「先繳費的工作請勿應徵」) removes the whole clause.
NEG_WARN = re.compile(r"(?:請勿|切勿|不要|別)(?:應徵|理會|相信|回覆|回應|上當|受騙|點開|點擊)")
SENTENCE = re.compile(r"[^。！？!?\n；;]+[。！？!?\n；;]*")
# Clauses or sentences that describe a scam to warn others, unless they also make a request.
EDU = re.compile(r"(?<!不)(?:都|就|全|皆|一定|那就|那都)(?:是|為)詐騙|詐騙手法|防詐宣導|反詐宣導|宣導")
REQUEST = re.compile(r"請(?:先|你|您|至|到|依|加|點|匯|轉|繳|提供)|\[(?:帳號|網址|遮蔽網址|通訊帳號|代碼)\]")
CLAUSE = re.compile(r"[，,]|但(?:是)?|然而|不過|可是|改為|改成|改請|另外|還是要|直接")
MASKED = re.compile(r"hxxps?://|\[\.\]|【點】|\[遮蔽網址\]", re.I)
LEVEL = {"no_obvious_risk": 0, "caution": 1, "high": 2}


FULLWIDTH = str.maketrans({",": "，", ":": "：", ";": "；", "!": "！", "?": "？", "~": "～", "(": "（", ")": "）"})


def normalize(text):
    """NFKC for matching (ＡＴＭ→ATM), then restore CJK punctuation so quotes read naturally."""
    text = re.sub(r"[\u200b-\u200f\ufeff\u2060]", "", unicodedata.normalize("NFKC", text))
    return re.sub(r"(?<=[^\x00-\x7f])[,:;!?~()]|[,:;!?~()](?=[^\x00-\x7f])",
                  lambda m: m[0].translate(FULLWIDTH), text)


def _active(sentence):
    """Drop negated clause tails such as 「不用先儲值」."""
    out, pos = [], 0
    for m in list(CLAUSE.finditer(sentence)) + [None]:
        end = m.start() if m else len(sentence)
        clause = sentence[pos:end]
        if NEG_WARN.search(clause) or (EDU.search(clause) and not REQUEST.search(clause)):
            clause = ""
        cut = NEG_ALWAYS.search(clause)
        for neg in NEG.finditer(clause):
            if clause[:neg.start()].endswith("要"):
                continue
            if NEG_ACTION.match(clause, neg.end()):
                cut = neg if cut is None or neg.start() < cut.start() else cut
                break
        if cut:
            clause = clause[:cut.start()]
        out.append(clause)
        if m:
            out.append(" ")
            pos = m.end()
    return "".join(out)


def _quote(text):
    text = text.strip(" ，,。；;\n")
    return text if len(text) <= 90 else text[:88] + "…"


def scan(masked):
    """Return [(Pattern, quote)] for rules supported by a window of up to 3 sentences."""
    sentences = [m[0] for m in SENTENCE.finditer(masked)] or [masked]
    active = ["" if EDU.search(s) and not REQUEST.search(s) else _active(s) for s in sentences]
    found = []
    for rule in RULEBOOK:
        hit = None
        for size in (1, 2, 3):
            for i in range(len(sentences) - size + 1):
                window = " ".join(active[i:i + size])
                if all(re.search(g, window, re.I) for g in rule.groups):
                    hit = "".join(sentences[i:i + size])
                    break
            if hit:
                break
        if hit:
            found.append((rule, _quote(hit)))
    return found


def active_text(masked):
    """Negation-stripped text, used to decide whether a low-risk verdict is plausible."""
    return " ".join("" if EDU.search(s) and not REQUEST.search(s) else _active(s)
                    for s in ([m[0] for m in SENTENCE.finditer(masked)] or [masked]))


def topic_of(found):
    for rule, _ in found:
        if rule.topic != "other":
            return rule.topic
    return "other"
