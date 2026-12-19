"""Project local phrase relationships to fixed summaries. No free text leaves this module."""
import re
import unicodedata

SIGNALS = (
    ("查核受到阻礙",r"拒絕.{0,8}(核|見面|視訊|證明|通話|出示)|(?:阻止|不准|禁止|不讓).{0,8}(核|詢問|聯絡|查|確認|求證)"),
    ("未核實即要求付款",r"(?:未看|未核|未確認|未簽|沒看|沒有看|看房前|面試|職缺|錄取|領獎|入職|求職|退款|退費).{0,18}(先付|先繳|先交|先匯|收費|付款|訂金|押金|費用)"),
    ("索取金融工具或證件",r"(?:要求|交出|索取|上繳|寄出|交付|提供|借用|收走).{0,9}(?:提款卡|存摺|金融卡|銀行卡|證件|護照|信用卡)"),
    ("代收款項或出借帳戶",r"代收.{0,8}(?:錢|款)|出借.{0,6}帳戶|借用.{0,6}帳戶"),
    ("異常報酬承諾",r"保證獲利|穩賺|零風險|絕無風險|保證回本|保證高薪|不會虧損"),
    ("證明或身分有疑點",r"盜用|冒充|假冒|不同.{0,8}(相同|同一).{0,6}(票|座位|證明)|來路不明|身分不明|查無.{0,4}訂單"),
    ("陌生人提出金錢要求",r"(?:陌生|不認識|網友|不明|自稱).{0,20}(?:借錢|借款|付款|繳費|匯款|付費|押金|代付|交錢)"),
    ("要求脫離原交易管道",r"(?:避開|繞過|離開|拒用).{0,8}(官方|平台|平臺|售票)"),
)
# Remove only the matched protective phrase, never a full message or a separate demand.
EDUCATION = re.compile(r"(?:不需(?:要)?|無須|不用|不必|請勿|切勿)(?:先|預先)?(?:繳交|繳納|繳|支付|付)(?:保證金|押金|費用)|(?<!要)(?:切勿|請勿|不要|禁止|避免|不可|不需要|不必|無須|不用|拒絕|不)(?:立即|馬上|隨意|輕易|向陌生人)?(?:先付費用|先付費|收費|付款|交出|提供|出借|轉帳|匯款|分享螢幕|共享螢幕|開啟遠端控制)(?:提款卡|金融卡|存摺|證件|帳戶)?|(?:轉帳|匯款)前(?:請|要)?先(?:核對|確認|查證)|(?:老師|講師)(?:正在)?分享螢幕(?:示範|教學)|(?:保證金|訂金)(?:退還進度|收據)|(?:個資|資料)保密義務")


def enrich(text, tools):
    from app.tools.checks import RULES
    text = unicodedata.normalize("NFKC",text)
    remaining = EDUCATION.sub(" ",text)
    flags = tools[3]
    evidence = list(flags["evidence"])
    if remaining != text and not re.search(r"但|改用|改為|改成|否則|不過|反而|另外|改請|要求|必須|https?://", text, re.I):
        # Remove only signals that disappeared, preserving URL and list evidence.
        labels = {"付款相關詞":"payment","涉及螢幕分享或遠端控制":"screen","要求保密":"isolation","時間壓力":"urgency"}
        evidence = [e for e in evidence if e["excerpt"] not in labels or
                    re.search(RULES[labels[e["excerpt"]]],remaining,re.I)]
        search_text = remaining
    else:
        search_text = text
    for i,(label,pattern) in enumerate(SIGNALS):
        if any(re.search(pattern,part) for part in re.split(r"[，。！？；,;!?\n]",search_text)):
            evidence.append(dict(id=f"context:{i}",kind="tool",source_id="red_flags",
                                 source_date=None,source_page=None,excerpt=label))
    return [*tools[:3],dict(flags,evidence=evidence,status=("match" if evidence else "no_match")
                           if flags["status"] in ("match","no_match") else flags["status"]),*tools[4:]]


