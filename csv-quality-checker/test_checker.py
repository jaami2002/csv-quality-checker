import json
import tempfile
import unittest
from pathlib import Path

from checker import check, write_report

HERE = Path(__file__).parent


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.rules = json.loads((HERE / "rules.json").read_text(encoding="utf-8"))

    def test_counts_failures_in_sample(self):
        count, results = check(HERE / "sample_orders.csv", self.rules)
        failures = {(r["column"], r["rule"]): r["failures"] for r in results}
        self.assertEqual(count, 5)
        self.assertEqual(sum(failures.values()), 7)
        self.assertEqual(failures[("order_id", "unique")], 1)

    def test_missing_column_raises(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            check(HERE / "sample_orders.csv", {"nope": [{"type": "required"}]})

    def test_report_escapes_html(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "r.html"
            write_report(path, "<x>.csv", 0, [])
            self.assertIn("&lt;x&gt;.csv", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
