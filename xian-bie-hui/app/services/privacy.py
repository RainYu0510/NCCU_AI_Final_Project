"""Replace personal values with fixed placeholders before anything leaves the machine.

Only values are masked. Keywords such as 身分證、帳號、驗證碼 stay, so the
meaning of a request survives while the identifier itself does not.
Chinese personal names and free-form addresses are not detected; the UI asks
users to remove them before submitting.
"""
import re

END = r"[^\s，。！？；、）)」』\]]"
LINKCHAR = r"[^\s，。！？；、）)」』]"
# (label, pattern). A pattern with a "keep" group keeps that prefix and masks the rest.
# Order matters: links and secrets first, then identifiers, then long digit runs.
HOST = r"(?<![A-Za-z0-9@.\-])(?:www\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?![A-Za-z0-9@\-])"
PATH = r"(?:[:/][A-Za-z0-9._~:/?#@!$&*+=%-]*)?"
_RULES = (
    ("遮蔽網址", rf"hxxps?://{LINKCHAR}+|[a-z0-9-]+(?:\[\.\]|【點】|\(\.\)|\(dot\)|\[dot\]){LINKCHAR}*"),
    ("電子郵件", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("網址", rf"https?://{END}+|{HOST}{PATH}|(?<![\d.])\d{{1,3}}(?:\.\d{{1,3}}){{3}}(?![\d.]){PATH}"),
    ("金鑰", r"\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{8,}|(?P<keep>\bbearer\s+)[A-Za-z0-9._-]{8,}"),
    ("密碼", r"(?P<keep>(?:密碼|password|passwd|pwd)\s*(?:是|為|:|：|=)?\s*)[A-Za-z0-9!@#$%^&*._+=-]{3,}"),
    ("驗證碼", r"(?P<keep>(?:驗證碼|認證碼|動態密碼|OTP碼?)\s*(?:是|為|:|：)?\s*)[A-Za-z0-9]{3,8}(?:[\s-][A-Za-z0-9]{3,8})?(?![A-Za-z0-9])"
               r"|(?<![A-Za-z0-9])\d{4,8}(?=\s*(?:是|為)?\s*(?:您|你)?的?\s*(?:交易|登入|簡訊)?\s*(?:驗證碼|認證碼|OTP))"),
    ("通訊帳號", r"(?<![\w.])@[\w.\-]+|(?P<keep>(?:LINE|賴)\s*(?:ID)?\s*(?:是|為|:|：)?\s*)(?!pay\b|客服|好友)[A-Za-z0-9][\w.\-]{2,}"),
    ("身分證號", r"(?<![A-Za-z0-9])[A-Z][12A-D89]\d{8}(?!\d)"),
    ("電話", r"(?:\+?886[\s-]?|0)9\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)|(?<!\d)\(?0\d{1,2}\)?[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)"),
    ("卡號", r"(?<!\d)(?:\d{4}[\s-]){3}\d{4}(?!\d)|(?<!\d)\d{4}[\s-]\d{6}[\s-]\d{5}(?!\d)"),
    ("帳號", r"(?<![\w,])(?:[\dxX*]{2,}-){1,3}[\dxX*]{3,}(?![\w,])|(?<![\d,.$])\d{7,}(?![\d,.]|\s*(?:元|塊|萬))"),
    ("代碼", r"(?P<keep>代碼(?:繳費)?\s*[:：]?\s*)[A-Z0-9]{5,}(?![A-Z0-9])"),
)
_PATTERNS = [(label, re.compile(p, re.I)) for label, p in _RULES]
PLACEHOLDER = re.compile(r"\[(?:%s)\]" % "|".join(label for label, _ in _RULES))


def mask(text):
    """Return masked text and the sorted placeholder kinds that were used."""
    kinds = set()
    for label, pattern in _PATTERNS:
        def swap(m, label=label):
            kinds.add(label)
            keep = m.groupdict().get("keep") or ""
            return keep + f"[{label}]"
        text = pattern.sub(swap, text)
    return text, sorted(kinds)
