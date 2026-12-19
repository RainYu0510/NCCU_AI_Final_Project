import unittest
from experiments.evaluate import dataset,metrics
from experiments.paired import summarize


class EvaluationTests(unittest.TestCase):
    def test_fixed_cases(self):
        rows=dataset()
        self.assertEqual(len({r["id"] for r in rows}),60)
        self.assertTrue(all(r["rationale"] for r in rows))

    def test_abstention(self):
        rows=[dict(label=l,prediction=p,ms=1,error="") for l in ("risk","normal")
              for p in ("high","no_obvious_risk","unknown")]
        m=metrics(rows)
        self.assertEqual(m["accuracy"],.3333)
        self.assertEqual(m["answered_accuracy"],.5)
        self.assertEqual(m["unknown"],.3333)
        self.assertIsNone(metrics([rows[-1]])["answered_accuracy"])

    def test_validation(self):
        row=dict(pair="P01",pre="2",post="4",consent="yes",rounds="3")
        self.assertNotIn("change",summarize([row]))
        self.assertEqual(summarize([dict(row,pair=f"P0{i}") for i in range(1,6)])["change"],2)
        for rows in ([row,row],[dict(row,consent="no")],[dict(row,pre="11")]):
            with self.assertRaises(ValueError):
                summarize(rows)
        self.assertEqual(summarize([])["n"],0)

