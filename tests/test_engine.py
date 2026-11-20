import unittest
from pathlib import Path
from enterprise.engine import load_sales, summarize, group_total
from enterprise.nlp import parse_question, answer_question

BASE=Path(__file__).resolve().parents[1]

class EnterpriseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=load_sales(BASE/"data"/"sample_sales.csv")
    def test_summary_has_positive_records(self):
        s=summarize(self.data)
        self.assertGreater(s["records"],0)
        self.assertGreaterEqual(s["revenue"],s["profit"])
    def test_arabic_intent(self):
        self.assertEqual(parse_question("ما أكثر المنتجات ربحًا؟")["intent"],"PRODUCT_RANK")
    def test_question_returns_rows(self):
        result=answer_question("ما أداء الفروع؟",self.data)
        self.assertTrue(result.get("rows"))
    def test_group_total(self):
        self.assertTrue(group_total(self.data,"product"))

if __name__=="__main__":
    unittest.main()
