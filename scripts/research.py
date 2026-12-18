"""Structure and evidence checks for the full public brand report."""

import json
import re
import warnings

CHAPTERS = (
    ("identity", "model"),
    ("policy", "economy", "society", "technology"),
    ("demand", "market", "value_chain", "forces"),
    ("position", "portfolio", "pricing", "channels", "promotion"),
    ("buyers", "friction", "journey"),
    ("alternatives", "rivals", "comparison"),
    ("disclosures", "drivers", "economics", "loop"),
    ("swot", "choices", "priority", "health", "risk"),
)


def validate_study(doc):
    if doc["mode"] != "public" or doc.get("strategy"):
        return
    if doc.get("coverage") == "focus":
        if "专题" not in doc["report_type"]:
            raise ValueError("专题需在报告标题中说明范围")
        return
    if doc.get("coverage", "full") != "full" or len(doc["brief"]) != 3:
        raise ValueError("完整版需要三条核心判断及正确的覆盖范围")
    sections = doc["sections"]
    prose = json.dumps(sections, ensure_ascii=False)
    phrases = re.findall(
        r"可能|或许|无法确认|尚无法|公开资料有限|仍需验证|不能据此|仅供参考|不代表",
        prose,
    )
    if len(phrases) >= 4:
        warnings.warn(
            "多处限制语，请逐句复核并合并重复边界，保留关键反证。", stacklevel=2
        )
    if len(sections) != len(CHAPTERS):
        raise ValueError("完整背调需要品牌画像与七章研究")
    for i, (section, required) in enumerate(zip(sections, CHAPTERS), 1):
        studies = [b for b in section[2] if isinstance(b, dict) and "study" in b]
        if sorted(b["study"] for b in studies) != sorted(required):
            raise ValueError(f"第 {i} 章研究项应为 {required}")
        for block in studies:
            body = block["body"]
            if (
                not isinstance(body, list)
                or not body
                or not re.search(r"\[\^[A-Za-z0-9_-]+\]", json.dumps(body))
            ):
                raise ValueError("研究项需要内容和引用 " + block["study"])
            if block["study"] in ("model", "swot") and not any(
                isinstance(item, dict) and block["study"] in item for item in body
            ):
                raise ValueError("缺少结构图 " + block["study"])
        if not any(
            isinstance(item, dict)
            and "evidence" in item
            and item["evidence"][0] == "分析推断"
            for item in section[2]
        ):
            raise ValueError(f"第 {i} 章缺少分析结论")
