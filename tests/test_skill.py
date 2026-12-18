import csv
import sys
import tempfile
import unittest
from pathlib import Path

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base / "scripts"))
from operations import audit
from render import read, render


class TestLens(unittest.TestCase):
    def sample(self, **changes):
        with (base / "examples/synthetic.csv").open() as f:
            rows = list(csv.DictReader(f))
        rows[0].update(changes)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.csv"
            with path.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=rows[0].keys())
                w.writeheader()
                w.writerows(rows)
            return audit(path, "synthetic")["rows"]

    def test_totals(self):
        rows = self.sample()
        self.assertEqual(sum(float(r["contribution"]) for r in rows), 4025)
        self.assertEqual(rows[1]["cover_days"], "8.0")
        self.assertEqual(rows[2]["per_shipped"], "10.65")

    def test_partial(self):
        x = self.sample(variable_cost="", lead_days="")[0]
        self.assertEqual(
            (x["gross"], x["contribution"], x["cover_days"], x["supply"]),
            ("2170.00", "—", "24.0", "未判定"),
        )
        self.assertEqual(self.sample(shipped="0", returned="0")[0]["per_shipped"], "—")

    def test_invalid(self):
        for edit in [
            {"currency": "USD"},
            {"sku": "分格盒"},
            {"returned": "300"},
            {"available": "-3"},
            {"net_sales": "NaN"},
            {"stock_date": ""},
        ]:
            with self.assertRaises(ValueError):
                self.sample(**edit)

    def test_build(self):
        metrics = audit(base / "examples/synthetic.csv", "synthetic")
        self.assertEqual(metrics, read(base / "examples/metrics.json"))
        for name, html in [
            ("public", "report"),
            ("notion", "notion"),
            ("synthetic", "synthetic"),
            ("gtm", "gtm"),
        ]:
            doc = read(base / f"examples/{name}.json")
            figures = metrics if "metric_scope" in doc else None
            self.assertEqual(
                render(doc, figures), (base / f"examples/{html}.html").read_text()
            )
            doc["brief"] = [["来源", "丢失的来源[^missing]", 1]]
            with self.assertRaises(ValueError):
                render(doc, figures)

    def test_brackets_and_injection(self):
        doc = read(base / "examples/public.json")
        doc["intro"] += "[500ml] <script>alert(1)</script>"
        html = render(doc)
        self.assertIn("[500ml] &lt;script&gt;", html)
        self.assertNotIn("<script>alert(1)", html)

    def test_unused(self):
        doc = read(base / "examples/public.json")
        doc["sources"]["unused"] = doc["sources"]["go"]
        with self.assertRaises(ValueError):
            render(doc)

    def test_boundaries(self):
        doc = read(base / "examples/synthetic.json")
        metrics = read(base / "examples/metrics.json")
        with self.assertRaises(ValueError):
            render(doc)
        metrics["mode"] = "private"
        with self.assertRaises(ValueError):
            render(doc, metrics)
        metrics["mode"] = "synthetic"
        metrics["scope"]["currency"] = "CNY"
        with self.assertRaises(ValueError):
            render(doc, metrics)
        with self.assertRaises(ValueError):
            render(read(base / "examples/public.json"), metrics)

    def test_force(self):
        from files import save

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a"
            save(path, "before")
            with self.assertRaises(FileExistsError):
                save(path, "changed")
            self.assertEqual(path.read_text(), "before")
            save(path, "after", True)
            self.assertEqual(path.read_text(), "after")
            with self.assertRaises(ValueError):
                save(path, "oops", True, [path])

    def test_source_dates(self):
        doc = read(base / "examples/public.json")
        doc["sources"]["go"][4] = "2027-01-01"
        with self.assertRaises(ValueError):
            render(doc)

    def test_link(self):
        doc = read(base / "examples/public.json")
        doc["sources"]["go"][-1] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            render(doc)

    def test_output_pipeline(self):
        import subprocess

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.html"
            metrics = Path(folder) / "metrics.json"
            cmd = [
                sys.executable,
                "-B",
                str(base / "scripts/render.py"),
                str(base / "examples/gtm.json"),
                str(path),
                "--metrics",
                str(metrics),
                "--csv",
                str(base / "examples/synthetic.csv"),
                "--force",
            ]
            data = (base / "examples/metrics.json").read_text()
            metrics.write_text(data)
            subprocess.run(cmd, check=True)
            self.assertIn("10.65", path.read_text())
            metrics.write_text(data.replace("10.65", "99.65"))
            self.assertNotEqual(
                subprocess.run(cmd, check=False, capture_output=True).returncode, 0
            )
            self.assertNotIn("99.65", path.read_text())
