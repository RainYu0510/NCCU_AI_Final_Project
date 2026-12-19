"""Fictional training content. Preserve prior versions for active rounds."""
from decimal import Decimal, ROUND_HALF_UP

VERSION = "1"
BANK = {}


def add(key, category, text, actions, signals, answer, risks, lesson):
    def options(prefix, values):
        return [{"id": f"{prefix}{i}", "text": v} for i, v in enumerate(values, 1)]

    public = dict(id=key, category=category, text="【虛構練習】" + text,
                  action_options=options("a", actions), signal_options=options("s", signals))
    correct = [f"s{i}" for i in risks]
    if (key in BANK or not 1 <= answer <= len(actions) or not 1 <= len(set(correct)) <= 8
            or len(correct) != len(set(correct)) or not all(1 <= i <= len(signals) for i in risks)):
        raise ValueError("invalid scenario")
    BANK[key] = (public, f"a{answer}", correct, lesson)


add("01","rent","還沒看房，刊登者就要求今天先付訂金，且不願證明出租權。",
    ["先付訂金","約看房並核對出租權","只看照片就決定"],
    ["催促付款","附有房間照片","出租權不明"],2,[1,3],
    "看房後再核對出租權與合約。照片無法證明對方有權出租。")
add("02","job","兼職面試前，招募者要求交出提款卡，並拒絕說明公司名稱。",
    ["拒絕交卡並向學校職涯中心查證","交卡後再問","只確認薪水"],
    ["要求交卡","雇主身分不明","工作是兼職"],1,[1,2],
    "提款卡應由本人保管。透過職涯中心或公開登記資料核對雇主。")
add("03","tickets","二手票賣家只提供票券截圖，拒絕使用官方轉讓管道。",
    ["相信截圖","請朋友代付","查閱主辦方公布的轉讓規則"],
    ["活動在週末","只有截圖","拒用官方轉讓"],3,[2,3],
    "截圖可以重複使用。依主辦方公告確認票券能否轉讓。")
add("04","support","自稱客服的人突然來電，要求你說出一次性驗證碼。",
    ["透露部分驗證碼","掛斷後自行找官方客服","繼續照來電指示操作"],
    ["來電身分未核實","索取驗證碼","通話使用中文"],2,[1,2],
    "驗證碼只能自己使用。掛斷後從官方網站另找客服電話。")
add("05","rent","租約上的出租人和收款人不同，對方拒絕出示授權文件。",
    ["暫停簽約並核對書面授權","只看租金","忽略姓名差異"],
    ["租約有頁碼","收款人不一致","拒絕出示授權"],1,[2,3],
    "收款人不同時，先核實代收關係，並確認租約及收據。")
add("06","job","工作內容一直沒說清楚，面試前卻要繳保證金。",
    ["先繳再問","只看職稱","暫停應徵並查核雇主"],
    ["職務內容模糊","面試前收費","採線上面試"],3,[1,2],
    "先取得明確的工作內容和聘僱條件，遇到預收費用先停下查證。")
add("07","tickets","同一張座位票出現在不同賣家的貼文中，有人催你馬上付款。",
    ["比誰回覆快","停止付款並向售票單位核實","只選價格低的"],
    ["同一座位重複刊登","演出有座位","催促付款"],2,[1,3],
    "同一座位重複出售值得警覺。先查核票源，別讓時間壓力替你決定。")
add("08","support","收到未申請的退款通知，對方要求你開啟螢幕分享。",
    ["停止分享並從官方管道查詢訂單","照要求分享","只問退款時間"],
    ["通知在下午","未申請退款","要求分享螢幕"],1,[2,3],
    "先自行查閱訂單。螢幕分享可能讓陌生人看到私人資訊。")


def grade(item, action, signals):
    public, answer, correct, _ = item
    if (action not in [o["id"] for o in public["action_options"]]
            or not set(signals) <= {o["id"] for o in public["signal_options"]}):
        raise ValueError("invalid option")
    hits = sorted(set(correct) & set(signals))
    extra = sorted(set(signals) - set(correct))
    missed = sorted(set(correct) - set(signals))
    points = Decimal(50 * max(0, len(hits)-len(extra))) / len(correct)
    return dict(score=50 * (answer == action) + int(points.quantize(Decimal("1"), rounding=ROUND_HALF_UP)),
                action_correct=answer == action, correct_signal_ids=hits,
                missed_signal_ids=missed, extra_signal_ids=extra)
