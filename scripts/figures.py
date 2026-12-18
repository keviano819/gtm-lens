"""Deterministic, offline figures. Text is escaped by the caller, never used as CSS."""

import re
from decimal import Decimal
from html import escape


def resolve(text, metrics):
    def substitute(match):
        if not metrics:
            raise ValueError("缺少经营数据")
        sku, field = match.groups()
        row = (
            metrics["totals"]
            if sku == "total"
            else next((r for r in metrics["rows"] if r["sku"] == sku), {})
        )
        value = row.get(field)
        if not isinstance(value, str) or value == "—":
            raise ValueError("该判断缺少字段或分母 " + match[0])
        return value

    result = re.sub(r"\{\{([^{}:]+):([a-z_]+)\}\}", substitute, text)
    if "{{" in result or "}}" in result:
        raise ValueError("字段引用错误")
    return result


def numeric(value):
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError("图表需要非负有限值")
    return number


def bars(spec, fmt):
    title, unit, rows, caption = spec
    values = [numeric(r[1]) for r in rows]
    maximum = max(values) or 1
    lines = ""
    for (name, _, source), value in zip(rows, values):
        if "[^" not in source:
            raise ValueError("图表数据缺来源")
        lines += f'<div class="bar"><span>{fmt(name)}</span><div class="track"><i style="width:{100 * value / maximum:.2f}%"></i></div><b>{escape(unit)}{value:,.2f}{fmt(source)}</b></div>'
    return f"<figure><h3>{fmt(title)}</h3>{lines}<figcaption>{fmt(caption)}</figcaption></figure>"


def stock(metrics):
    currency = escape(metrics["scope"]["currency"])
    rows = metrics["rows"]
    maximum = max(
        [
            numeric(r[k])
            for r in rows
            for k in ("cover_days", "lead_days")
            if r[k] != "—"
        ]
        + [1]
    )
    result = f"<figure><h3>每件贡献与供货风险</h3><figcaption>左侧金额为每发一件的贡献（{currency}）。横条为库存覆盖天数，红线为补货交期。</figcaption>"
    for row in rows:
        days, lead = row["cover_days"], row["lead_days"]
        bar = (
            ""
            if days == "—"
            else f'<i style="width:{numeric(days) * 100 / maximum:.3f}%"></i>'
        )
        line = (
            ""
            if lead == "—"
            else f'<em style="left:{numeric(lead) * 100 / maximum:.3f}%"></em>'
        )
        result += f'<div class="inventory"><b>{escape(row["sku"])}　{escape(row["per_shipped"])}</b><div class="track">{bar}{line}</div><span>覆盖 {escape(days)} 天 / 交期 {escape(lead)} 天 · {escape(row["supply"])}</span></div>'
    return result + "</figure>"


def timeline(rows, fmt):
    return (
        '<ol class="history">'
        + "".join(
            f"<li><b>{fmt(when)}</b><div>{fmt(body)}</div></li>" for when, body in rows
        )
        + "</ol>"
    )


def matrix(kind, rows, fmt):
    size = {"model": 9, "swot": 4}[kind]
    if len(rows) != size or len({r[0] for r in rows}) != size:
        raise ValueError("画布需九项，SWOT 需四项，标题不可重复")
    items = "".join(
        f"<div><b>{fmt(label)}</b><p>{fmt(body)}</p></div>" for label, body in rows
    )
    return f'<div class="matrix {kind}">{items}</div>'


def positioning(spec, fmt):
    title, unit, groups, caption = spec
    maximum = max(numeric(row[1]) for _, rows in groups for row in rows) or 1
    result = f'<figure class="map"><h3>{fmt(title)}</h3>'
    for label, rows in groups:
        points = []
        legend = []
        positions = []
        for index, (name, value, ref) in enumerate(rows, 1):
            if "[^" not in ref:
                raise ValueError("定位图缺来源")
            x = 5 + 90 * float(numeric(value) / maximum)
            y = 19
            while any(abs(x - old_x) < 12 and y == old_y for old_x, old_y in positions):
                y += 32
            positions.append((x, y))
            points.append(
                f'<circle cx="{x:.2f}%" cy="{y}" r="13"/><text x="{x:.2f}%" y="{y + 4}" text-anchor="middle">{index}</text>'
            )
            legend.append(
                f"<span>{index}　{fmt(name)} <strong>{escape(unit)}{numeric(value):.2f}</strong>{fmt(ref)}</span>"
            )
        height = max(y for _, y in positions) + 19
        result += f'<div class="group"><b>{fmt(label)}</b><svg aria-hidden="true" width="100%" height="{height}"><line x1="5%" x2="95%" y1="19" y2="19" stroke="currentColor"/>{"".join(points)}</svg><div>{"".join(legend)}</div></div>'
    return (
        result
        + f"<figcaption>横轴从 {escape(unit)}0 到 {escape(unit)}{maximum:.2f}。{fmt(caption)}</figcaption></figure>"
    )
