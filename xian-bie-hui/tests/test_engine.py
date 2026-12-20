"""Verify engine 2.0 regression: masking, local rules and negation. Offline, fictional data."""
import unittest
from app.services.privacy import mask
from app.services.signals import scan, normalize
from experiments.check14_cases import SUSPICIOUS, NORMAL, PAIRS


def levels(text):
    return {r.level for r, _ in scan(mask(normalize(text))[0])}


class EngineTests(unittest.TestCase):
    def test_mask_values_not_keywords(self):
        text, kinds = mask("身分證 A123456789，帳號 700-12345678901，電話 0912 345 678，信箱 a.b@x.com")
        for value in ("A123456789", "12345678901", "0912", "a.b@"):
            self.assertNotIn(value, text)
        self.assertIn("身分證", text)
        self.assertEqual(kinds, sorted(["帳號", "身分證號", "電子郵件", "電話"]))

    def test_amounts_kept(self):
        text, _ = mask("共 $28,500，月領5萬，日領3000，保證金5000元")
        self.assertIn("28,500", text)
        self.assertIn("5000元", text)

    def test_masked_links(self):
        for raw in ("hxxps://7-11-ship[.]top/rent", "abc[.]com/x", "https://a.example.com/?q=1", "evil-shop.xyz"):
            with self.subTest(raw=raw):
                text, kinds = mask("請點 " + raw + " 付款")
                self.assertNotIn(raw, text)
                self.assertTrue(kinds)

    def test_check14_flagged(self):
        for i, text in enumerate(SUSPICIOUS, 1):
            with self.subTest(case=i):
                self.assertTrue(levels(text) & {"high", "caution"})

    def test_normal_quiet(self):
        for i, text in enumerate(NORMAL, 1):
            with self.subTest(case=i):
                self.assertEqual(levels(text), set())

    def test_pairs(self):
        for negated, affirmative in PAIRS:
            with self.subTest(text=affirmative):
                self.assertEqual(levels(negated), set())
                self.assertIn("high", levels(affirmative))

    def test_quote_is_original_sentence(self):
        found = scan(mask(normalize(SUSPICIOUS[6]))[0])
        self.assertTrue(found)
        self.assertIn("先儲值1000解鎖高佣金任務", found[0][1])

    def test_more_mask_formats(self):
        for raw, value in (("123456為您的交易驗證碼", "123456"), ("您的OTP碼 654321", "654321"),
                           ("驗證碼是 1234 5678", "5678"), ("密碼abc12345", "abc12345"),
                           ("password=hunter22", "hunter22"), ("加LINE abc123", "abc123"),
                           ("賴 abc123", "abc123"), ("卡號 3782 822463 10005", "822463"),
                           ("sk_live_abcdefghijk", "abcdefghijk"), ("請到 bit.ly/abc 付款", "bit.ly"),
                           ("lin.ee/xyz", "lin.ee"), ("http://192.168.1.1/a", "192.168"),
                           ("居留證 AC12345678", "AC123")):
            with self.subTest(raw=raw):
                self.assertNotIn(value, mask(raw)[0])
        self.assertEqual(mask("加LINE客服處理")[0], "加LINE客服處理")

    def test_negation_prefix_cannot_hide_demand(self):
        for text in ("不用擔心先轉五千訂金就幫你保留房子今天內", "不需面試只要先繳保證金3000元就能上工",
                     "不用懷疑請提供簡訊驗證碼給我", "別再猶豫了馬上匯款保證金",
                     "本平台配合反詐規定請先儲值3000元解鎖任務"):
            with self.subTest(text=text):
                self.assertIn("high", levels(text))

    def test_warnings_are_not_demands(self):
        for text in ("銀行不會打電話要你去ATM解除分期扣款", "如果有人要你先繳保證金才能上工，那就是詐騙",
                     "求職要先繳費的工作請勿應徵"):
            with self.subTest(text=text):
                self.assertEqual(levels(text), set())
