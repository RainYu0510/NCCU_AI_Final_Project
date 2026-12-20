import unittest
from app.services.context import enrich
from app.tools.checks import check
from app.services.verify import reflect


class ContextTests(unittest.TestCase):
    def flags(self,text):
        return enrich(text,check(text,{"demo.test"}))[3]["evidence"]

    def test_education(self):
        for text in ("打工面試不收費","面試不需要付款","看房前不要先付費用","我拒絕提供信用卡","請勿立即轉帳"):
            with self.subTest(text=text):
                self.assertFalse(self.flags(text))

    def test_mixed(self):
        for text in ("有人問我要不要轉帳","不要轉帳，但接著又要求匯款","請勿轉帳。有人要求出借帳戶","拒絕出示授權"):
            with self.subTest(text=text):
                self.assertTrue(self.flags(text))

    def test_refs(self):
        evidence=self.flags("某人要求寄出證件")
        self.assertNotIn("某人",str(evidence))
        self.assertTrue(evidence)
        with self.assertRaises(ValueError):
            reflect(dict(risk="no_obvious_risk",topic="other",reasons=[]), "某人要求寄出證件")
