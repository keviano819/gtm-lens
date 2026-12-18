"""Audit one comparable SKU cohort and return only metrics supported by its fields."""

import argparse
import csv
import json
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from files import save

KEYS = ["sku", "market", "channel", "currency", "start", "end"]
COUNT = ["shipped", "returned", "available", "lead_days"]
MONEY = ["net_sales", "goods_cost", "variable_cost"]
FIELDS = KEYS + COUNT + MONEY + ["stock_date"]


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def amount(raw, field):
    if not raw:
        return None
    pattern = r"\d{1,12}" if field in COUNT else r"\d{1,12}(?:\.\d{1,2})?"
    require(
        re.fullmatch(pattern, raw, re.ASCII),
        field + " 应为非负数，件数/天数取整，金额最多两位小数",
    )
    return Decimal(raw)


def show(value, n=2):
    if value is None:
        return "—"
    return str(value.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


def audit(path, mode):
    require(mode in ("private", "synthetic"), "需声明私有或合成")
    seen = set()
    rows = []
    scope = None
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        require(
            len(cols) == len(set(cols)) and set(KEYS) <= set(cols) <= set(FIELDS),
            "请按字段说明整理列名，检查重复、缺列或未知列",
        )
        for i, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"第 {i} 行长短不一")
            row = {k: v.strip() for k, v in row.items()}
            require(all(row[k] for k in KEYS), "缺少范围或商品")
            sku = row["sku"]
            require(sku not in seen, "同款重复，先检查连接倍增与行粒度")
            seen.add(sku)
            scope_key = {k: row[k] for k in KEYS[1:]}
            if scope is None:
                scope = scope_key
            require(scope == scope_key, "市场、渠道、币种或日期不一致，需拆组")
            require(re.fullmatch("[A-Z]{3}", row["currency"]), "币种应为三位大写字母")
            require(
                all(
                    re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row[k])
                    for k in ("start", "end")
                ),
                "日期必须为 YYYY-MM-DD",
            )
            days = (
                date.fromisoformat(row["end"]) - date.fromisoformat(row["start"])
            ).days + 1
            require(days > 0, "期间倒置")
            metrics = {key: amount(row.get(key), key) for key in COUNT + MONEY}
            shipped, returned, available, lead_days = [metrics[k] for k in COUNT]
            net, goods, fees = [metrics[k] for k in MONEY]
            require(
                returned is None or shipped is None or returned <= shipped,
                "退货件数超过同批发货，先核对跨期退货",
            )
            if available is not None:
                require(row.get("stock_date") == row["end"], "库存须为期末可用数")
            gross = net - goods if None not in (net, goods) else None
            contribution = gross - fees if None not in (gross, fees) else None
            rate = (
                returned * 100 / shipped if shipped and returned is not None else None
            )
            cover = (
                available * days / shipped
                if shipped and available is not None
                else None
            )
            supply = "未判定"
            if cover is not None and lead_days is not None:
                supply = (
                    "覆盖短于交期"
                    if cover < lead_days
                    else ("刚好到交期" if cover == lead_days else "覆盖长于交期")
                )
            gap_units = (
                max(Decimal(0), lead_days * shipped / days - available)
                if None not in (shipped, lead_days, available) and shipped
                else None
            )
            rows.append(
                {
                    "daily": show(shipped / days if shipped is not None else None, 2),
                    "shortfall": show(gap_units, 2),
                    "sku": sku,
                    "shipped": show(shipped, 0),
                    "returned": show(returned, 0),
                    "return_pct": show(rate, 1),
                    "net_sales": show(net),
                    "goods_cost": show(goods),
                    "variable_cost": show(fees),
                    "gross": show(gross),
                    "contribution": show(contribution),
                    "per_shipped": show(
                        contribution / shipped
                        if shipped and contribution is not None
                        else None
                    ),
                    "available": show(available, 0),
                    "cover_days": show(cover, 1),
                    "lead_days": show(lead_days, 0),
                    "supply": supply,
                    "missing": [k for k, v in metrics.items() if v is None],
                }
            )
    require(rows, "无商品行")
    totals = {}
    for name in (
        "shipped",
        "returned",
        "net_sales",
        "goods_cost",
        "variable_cost",
        "gross",
        "contribution",
    ):
        values = [row[name] for row in rows]
        totals[name] = (
            show(sum(map(Decimal, values)), 0 if name in COUNT else 2)
            if "—" not in values
            else "—"
        )
    totals["return_pct"] = "—"
    if totals["returned"] != "—" and totals["shipped"] not in ("—", "0"):
        totals["return_pct"] = show(
            100 * Decimal(totals["returned"]) / Decimal(totals["shipped"]), 1
        )
    return {
        "totals": totals,
        "mode": mode,
        "scope": scope,
        "days": days,
        "rows": rows,
        "checks": "只检查输入一致性。未对独立控制总额。— 表示缺字段或分母为零。",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="显式替换输出")
    parser.add_argument("input", type=Path)
    parser.add_argument("--mode", choices=["private", "synthetic"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        out = audit(args.input, args.mode)
        save(
            args.out,
            json.dumps(out, ensure_ascii=False, indent=2) + chr(10),
            args.force,
            [args.input],
        )
    except (ValueError, OSError, csv.Error) as e:
        parser.error(str(e))
