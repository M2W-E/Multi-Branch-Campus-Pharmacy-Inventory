import unittest, tempfile, csv
from pathlib import Path
from reports import StockRecord, ReportService
from demo_reports import records
class ReportTests(unittest.TestCase):
    def setUp(self): self.s=ReportService(records)
    def test_inventory(self): self.assertEqual(len(self.s.inventory()),3)
    def test_branch(self): self.assertEqual(len(self.s.inventory('Main')),1)
    def test_low(self): self.assertEqual(len(self.s.low_stock()),2)
    def test_threshold(self): self.assertEqual(len(ReportService([StockRecord('A','B',5,5,1)]).low_stock()),1)
    def test_empty_stock(self): self.assertEqual(self.s.out_of_stock()[0].medicine,'ORS')
    def test_value(self): self.assertEqual(self.s.valuation(),17500)
    def test_branch_value(self): self.assertEqual(self.s.valuation('Jinja'),2500)
    def test_summary(self): self.assertEqual(self.s.branch_summary()['Jinja']['units'],5)
    def test_empty(self): self.assertEqual(ReportService([]).valuation(),0)
    def test_unknown(self): self.assertEqual(self.s.inventory('Unknown'),[])
    def test_invalid(self):
        with self.assertRaises(ValueError): StockRecord('A','B',-1,5,1)
    def test_price(self):
        with self.assertRaises(ValueError): StockRecord('A','B',1,5,'NaN')
    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'report.csv'; self.s.export_csv(p,'Jinja')
            with p.open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),2)
            self.assertTrue(all(r['branch']=='Jinja' for r in rows))
