import unittest
import json
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

from financial_ratio_provenance import analyze


class TestReport(unittest.TestCase):
    def fixture(self):
        return json.loads(Path(__file__).with_name("example.json").read_text())

    def test_margin(self):
        r=analyze(self.fixture())["ratios"]["net_margin"];self.assertEqual(r["value"],Decimal(".08"));self.assertEqual(r["inputs"]["net_profit"]["source"],"synthetic report p.2")
    def test_stock_ratio(self):
        self.assertEqual(analyze(self.fixture())["ratios"]["current_ratio"]["value"],Decimal(2))
    def test_period_mismatch(self):
        r=analyze(self.fixture())["ratios"]["cash_conversion"];self.assertEqual(r["status"],"unavailable");self.assertIn("period",r["reason"])
    def test_missing(self):
        self.assertEqual(analyze(self.fixture())["ratios"]["debt_to_equity"]["reason"],"missing input")
    def test_zero_denominator(self):
        d=self.fixture();d["fields"]["revenue"]["value"]=0
        self.assertIsNone(analyze(d)["ratios"]["net_margin"]["value"])
    def test_scope(self):
        d=self.fixture();d["fields"]["current_assets"]["scope"]="standalone"
        self.assertIsNone(analyze(d)["ratios"]["current_ratio"]["value"])
    def test_basis_mismatch(self):
        d=self.fixture();f=d["fields"]["current_assets"];f.pop("date");f.update(basis="flow",start="2026-01-01",end="2026-12-31")
        self.assertIsNone(analyze(d)["ratios"]["current_ratio"]["value"])
    def test_unknown_ratio(self):
        d=self.fixture();d["ratios"]=["stock_pick"]
        with self.assertRaises(ValueError):analyze(d)

if __name__ == "__main__":
    unittest.main()
