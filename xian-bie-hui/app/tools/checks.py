"""Pure, offline checks. Never fetch a supplied URL."""
import re
import idna
from urllib.parse import urlsplit

LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
URL = re.compile(r"https?://[^\s<>\"'，：！？、；（）]+", re.I)
RULES = {"urgency": r"立即|限時|馬上|最後機會", "payment": r"匯款|轉帳|訂金|保證金",
         "secret": r"驗證碼|密碼|OTP", "isolation": r"不要告訴|保密",
         "screen": r"螢幕分享|分享螢幕|共享螢幕|螢幕共享|遠端控制"}


def normalize(host):
    host = host.lower().translate(str.maketrans("。．｡", "...")).removesuffix(".")
    if any(c in host for c in "ßς\u200c\u200d"):
        raise ValueError("ambiguous IDNA")
    host = idna.encode(host, uts46=True).decode("ascii")
    if len(host) > 253 or "." not in host or not all(LABEL.fullmatch(p) for p in host.split(".")):
        raise ValueError("invalid host")
    return host


def check(text, domains):
    hosts, flags = [], set()
    for raw in URL.findall(re.sub(r"(?i),(?=https?://)", " ", text)):
        try:
            url = urlsplit(raw.rstrip(".,;!)。"))
            if not url.hostname or "\\" in url.netloc:
                raise ValueError
            host = normalize(url.hostname)
            if url.port == 0:
                raise ValueError
            if url.username is not None:
                flags.add("userinfo")
            if any(p.startswith("xn--") for p in host.split(".")):
                flags.add("idn")
            hosts.append(host)
        except ValueError:
            flags.add("invalid_url")

    def result(name, items, status=None):
        evidence = []
        for i, value in enumerate(items):
            listed = name == "check_165"
            summary = {"url_parser": "已解析網址", "check_165": "網域曾列於停止解析清單",
                       "userinfo": "網址含使用者資訊", "idn": "國際化網域",
                       "invalid_url": "網址格式異常", "urgency": "時間壓力",
                       "payment": "付款相關詞", "secret": "驗證資訊", "isolation": "要求保密",
                       "screen": "涉及螢幕分享或遠端控制"}
            evidence.append(dict(id=f"{name}:{i}", kind="tool", source_id="176455" if listed else name,
                excerpt=summary[name if name in ("url_parser","check_165") else value],
                source_page="https://data.gov.tw/dataset/176455" if listed else None,
                source_date=domains[value] if listed and isinstance(domains, dict) else None))
        return dict(name=name, status=status or ("match" if items else "no_match"), evidence=evidence)

    hosts = sorted(set(hosts))
    failure = "failed" if "invalid_url" in flags else None
    status = "unavailable" if not domains else ("skipped" if not hosts else failure)
    return [result("url_parser", hosts, failure),
            result("check_165", [h for h in hosts if domains and h in domains], status),
            result("domain_format", sorted(flags)),
            result("red_flags", [k for k, pattern in RULES.items() if re.search(pattern, text, re.I)])]

