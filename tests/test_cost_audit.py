import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from cost_audit import audit, load_usage, row_cost

TABLE = {"currency": "USD", "note": "t", "models": {
    "main": {"tier": 2, "old": {"input_per_1m": 1, "output_per_1m": 2},
             "new": {"input_per_1m": 2, "output_per_1m": 4}},
    "lite": {"tier": 1, "old": {"input_per_1m": .1, "output_per_1m": .2},
             "new": {"input_per_1m": .1, "output_per_1m": .2}}}}

def row(**kw):
    base = {"model": "main", "task_type": "classification", "requests": 1,
            "input_tokens": 1_000_000, "output_tokens": 1_000_000,
            "cached_input_tokens": 0, "quality_sensitive": False}
    base.update(kw); return base

class T(unittest.TestCase):
    def test_cost_math(self):
        self.assertEqual(row_cost(row(), TABLE["models"]["main"]["old"]), 3.0)
    def test_cached_rate_defaults_to_input(self):
        r = row(cached_input_tokens=500_000)
        self.assertEqual(row_cost(r, TABLE["models"]["main"]["old"]), 3.0)
    def test_downgrade_safe_task(self):
        rep = audit([row()], TABLE)
        self.assertEqual(rep["rows"][0]["downgrade_to"], "lite")
        self.assertEqual(rep["total_new"], 6.0)
    def test_keep_quality_task(self):
        rep = audit([row(task_type="code_generation")], TABLE)
        self.assertIsNone(rep["rows"][0]["downgrade_to"])
    def test_keep_quality_sensitive(self):
        rep = audit([row(quality_sensitive=True)], TABLE)
        self.assertIsNone(rep["rows"][0]["downgrade_to"])
    def test_unknown_task_kept(self):
        rep = audit([row(task_type="mystery")], TABLE)
        self.assertIsNone(rep["rows"][0]["downgrade_to"])
    def test_missing_model_raises(self):
        with self.assertRaises(ValueError):
            audit([row(model="nope")], TABLE)
    def test_sample_files(self):
        here = Path(__file__).parent.parent
        rep = audit(load_usage(str(here / "sample/usage.csv")),
                    json.loads((here / "sample/prices.example.json").read_text()))
        self.assertGreater(rep["saving_pct"], 0)
        self.assertIn("EXAMPLE", rep["price_table_note"])

if __name__ == "__main__":
    unittest.main()
