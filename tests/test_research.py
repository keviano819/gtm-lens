"""Exercise the complete brand-report path with a local structural fixture."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from render import read, render


def fixture():
    doc = read(ROOT / "references/blueprint.json")
    doc.update(
        asof="2026-12-18",
        brand="结构测试",
        category="测试品类",
        scope="英国",
        intro="测试品牌介绍",
        question="测试发现",
        boundary="结构测试，非实际研究",
        sources={
            "test": [
                "测试来源",
                "英国",
                "GBP",
                "测试期间",
                "2026-12-18",
                "仅用于验证格式",
                "https://example.org/",
            ]
        },
    )
    for row in doc["snapshot"] + doc["brief"]:
        row[1] = "测试摘要"
    for _, _, items in doc["sections"]:
        for item in items:
            if "study" in item:
                if item["body"]:
                    for row in item["body"][0][item["study"]]:
                        row[1] = "测试内容[^test]"
                else:
                    item["body"] = ["测试内容[^test]"]
            else:
                item["evidence"][1] = "测试小结"
    return doc


class TestResearch(unittest.TestCase):
    def test_full(self):
        doc = fixture()
        del doc["coverage"]
        doc["sections"][5][2][2]["body"].append(
            {
                "map": [
                    "货架",
                    "£",
                    [["便携", [["甲", "10", "[^test]"], ["乙", "11", "[^test]"]]]],
                    "同店",
                ]
            }
        )
        html = render(doc)
        self.assertIn("matrix model", html)
        self.assertIn("matrix swot", html)
        self.assertIn("£11.00", html)
        self.assertEqual(html.count("测试小结"), 8)
        self.assertEqual(sum(len(s[2]) - 1 for s in doc["sections"]), 30)

    def test_missing_study(self):
        for i in range(8):
            doc = fixture()
            doc["sections"][i][2].pop(0)
            with self.subTest(chapter=i), self.assertRaisesRegex(ValueError, "研究项"):
                render(doc)

    def test_citation_and_conclusion(self):
        doc = fixture()
        doc["sections"][4][2][0]["body"] = ["无来源的画像"]
        with self.assertRaisesRegex(ValueError, "引用"):
            render(doc)
        doc = fixture()
        doc["sections"][7][2].pop()
        with self.assertRaisesRegex(ValueError, "分析结论"):
            render(doc)

    def test_matrix(self):
        doc = fixture()
        doc["sections"][0][2][1]["body"][0]["model"].pop()
        with self.assertRaisesRegex(ValueError, "九项"):
            render(doc)

    def test_repeated_caveats(self):
        doc = fixture()
        doc["sections"][2][2][0]["body"].append(
            "公开资料有限，无法确认。或许仍需验证。"
        )
        with self.assertWarnsRegex(UserWarning, "限制语"):
            render(doc)

    def test_focus_is_explicit(self):
        doc = read(ROOT / "examples/public.json")
        doc["report_type"] = "品牌商业分析报告"
        with self.assertRaisesRegex(ValueError, "专题"):
            render(doc)
        del doc["coverage"]
        with self.assertRaisesRegex(ValueError, "完整背调"):
            render(doc)
