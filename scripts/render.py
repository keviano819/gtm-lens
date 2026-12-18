"""Compile a decision brief to a single offline HTML file. Python 3.9+."""

import argparse
import base64
import datetime
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from figures import bars, matrix, positioning, resolve, stock, timeline
from files import save
from operations import audit
from research import validate_study

MODES = {
    "public": "公开资料调查",
    "private": "内部经营分析 · 限本地",
    "synthetic": "虚构品牌 · 全部数据为合成演示",
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def esc(s):
    check(isinstance(s, str) and s.strip(), "需要非空文本")
    return html.escape(s)


def date(s):
    datetime.date.fromisoformat(s)
    return esc(s)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def read(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique
    )


def render(d, metrics=None):
    """A report opens with identity and scope. Summaries link to evidence in chapters."""
    mode = d["mode"]
    kind = MODES[mode]
    if "metric_scope" in d:
        check(
            metrics
            and mode != "public"
            and metrics["mode"] == mode
            and metrics["scope"] == d["metric_scope"],
            "缺少计算结果或数据口径不匹配",
        )
        check(metrics["scope"]["end"] <= d["asof"], "数据期间晚于报告")
    else:
        check(metrics is None, "未声明经营口径")
    if d.get("strategy"):
        kind = (
            "GTM 提案 · 虚构品牌与合成经营数据"
            if mode == "synthetic"
            else "GTM 提案 · " + kind
        )
    theme = d.get("theme", "research")
    check(theme in ("research", "software", "ledger", "strategy"), "未知主题")
    stamp = date(d["asof"])
    sources = d["sources"]
    check(sources and d["sections"], "需要来源和正文")
    validate_study(d)
    used = {}
    chapters = d["sections"]
    numbers = {k: i for i, k in enumerate(sources, 1)}
    current = "top"

    def fmt(text):
        def cite(m):
            key = m[1]
            check(key in sources, "来源不存在 " + key)
            if key not in used:
                used[key] = []
            if current not in used[key]:
                used[key].append(current)
            n = numbers[key]
            return f'<a class="cite" aria-label="查看来源 {n}" href="#ref-{n}" title="{esc(sources[key][0])}">{n}</a>'

        s = re.sub(r"\[\^([A-Za-z0-9_-]+)\]", cite, esc(resolve(text, metrics)))
        check("[^" not in s, "来源键格式错误")
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def table(data):
        header, *rows = data
        check(
            rows and len(header) > 1 and all(len(r) == len(header) for r in rows),
            "表格列数不齐或无数据",
        )
        check(all("[^" not in x for x in header), "引用放在数据行")
        labels = "".join('<th scope="col">' + esc(x) + "</th>" for x in header)
        body = ""
        for row in rows:
            cells = "".join(
                f'<td data-key="{esc(k)}">{fmt(v)}</td>'
                for k, v in zip(header[1:], row[1:])
            )
            body += f'<tr><th scope="row">{fmt(row[0])}</th>{cells}</tr>'
        return f"<table><thead><tr>{labels}</tr></thead><tbody>{body}</tbody></table>"

    def block(x):
        if isinstance(x, str):
            return "<p>" + fmt(x) + "</p>"
        if isinstance(x, list):
            return table(x)
        if "study" in x:
            return (
                "<h3>"
                + esc(x["head"])
                + "</h3>"
                + "".join(block(item) for item in x["body"])
            )
        for key in ("model", "swot"):
            if key in x:
                return matrix(key, x[key], fmt)
        if "map" in x:
            return positioning(x["map"], fmt)
        if "bars" in x:
            return bars(x["bars"], fmt)
        if "timeline" in x:
            return timeline(x["timeline"], fmt)
        if "stock" in x:
            check(metrics, "库存图需要计算结果")
            return stock(metrics)
        if "evidence" in x:
            label, body = x["evidence"]
            levels = [
                "公开事实",
                "分析推断",
                "待补数据",
                "合成数据",
                "实验假设",
                "行动建议",
            ]
            check(label in levels, "未知证据标签")
            if label == "公开事实":
                keys = re.findall(r"\[\^([A-Za-z0-9_-]+)\]", body)
                check(
                    keys and all(sources.get(key, [""])[-1] for key in keys),
                    "公开事实须引用公开来源",
                )
            return f'<div class="finding level{levels.index(label)}"><b>{label}</b><p>{fmt(body)}</p></div>'
        if "head" in x:
            return "<h3>" + esc(x["head"]) + "</h3>"
        if "note" in x:
            title, body = x["note"]
            return f'<div class="note"><strong>{esc(title)}</strong><p>{fmt(body)}</p></div>'
        if "detail" in x:
            label, items = x["detail"]
            return (
                "<details><summary>"
                + esc(label)
                + "</summary>"
                + "".join(block(item) for item in items)
                + "</details>"
            )
        raise ValueError("未知正文格式")

    brand, category, report, scope = (
        esc(d[k]) for k in ("brand", "category", "report_type", "scope")
    )
    intro = fmt(d["intro"])
    question = fmt(d["question"])
    check(d["snapshot"] and d["brief"], "需要对象概览与调查摘要")
    snapshot = "".join(
        f"<div><dt>{esc(k)}</dt><dd>{fmt(v)}</dd></div>" for k, v in d["snapshot"]
    )
    overview = ""
    for label, text, num in d["brief"]:
        check(
            type(num) == int and 1 <= num <= len(chapters), "摘要须指向已存在的正文章节"
        )
        overview += f'<div class="point"><a href="#s{num}">{esc(label)} <span>↗</span></a><p>{fmt(text)}</p></div>'
    sections = ""
    labels = {"top": "报告概览"}
    for i, (short, title, items) in enumerate(chapters, 1):
        current = f"s{i}"
        check(items and short not in labels.values(), "章节不可为空或重复")
        labels[current] = esc(short)
        blocks = "".join(block(x) for x in items)
        sections += f'<section id="{current}"><div class="section-no">{i:02}　{esc(short)}</div><h2>{esc(title)}</h2>{blocks}</section>'
    links = "".join(
        f'<a href="#{target}"><small>{idx:02}</small>{name}</a>'
        for idx, (target, name) in enumerate(labels.items())
    )
    links += '<a href="#sources"><small>＋</small>资料来源</a>'
    refs = ""
    for key, (name, region, currency, when, access, note, url) in sources.items():
        n = numbers[key]
        check(key in used, "未引用的来源 " + key)
        check(date(access) <= stamp, "访问日期晚于报告")
        link = esc(name)
        if url:
            parsed = urlsplit(url)
            check(
                (mode != "synthetic" or d.get("strategy"))
                and parsed.scheme == "https"
                and parsed.hostname
                and parsed.username is None
                and not re.search(r"[\s\\\x00-\x1f]", url),
                "仅允许公开 HTTPS 原始链接",
            )
            link = f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{link} ↗</a>'
        else:
            check(mode != "public", "公开资料须给出处")
        back = " ".join(f'<a href="#{s}">返回{labels[s]}</a>' for s in used[key])
        refs += f'<li id="ref-{n}"><b>{n:02}</b><div>{link}<small>{esc(region)} · {esc(currency)} · {esc(when)} · 查阅 {access}</small>{esc(note)}<div class="back">{back}</div></div></li>'
    css = Path(__file__).with_name("layout.css").read_text(encoding="utf-8")
    if (
        d.get("coverage", "full") == "full"
        and mode == "public"
        and not d.get("strategy")
    ):
        css += Path(__file__).with_name("research.css").read_text(encoding="utf-8")
    js = Path(__file__).with_name("reader.js").read_text(encoding="utf-8")
    digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>{brand} · {category} · {report}</title><style>{css}</style></head>
<body class="{mode} {theme}"><div class="book"><aside><div class="mast"><b>{brand}</b><span>本期目录</span></div><nav aria-label="报告目录">{links}</nav></aside>
<div class="mobile"><details id="menu"><summary>目录</summary><nav aria-label="移动目录">{links}</nav></details><span>{brand}</span><a href="#top">回页首 ↑</a></div>
<main><header id="top"><div class="meta"><b>GTM Lens</b><span>{kind}</span><time>{stamp}</time></div><h1><span>{brand}</span><em>{report}</em></h1><p class="sub">{category}　/　{scope}</p><p class="intro">{intro}</p><p class="aim">{question}</p></header>
<div class="overview"><dl>{snapshot}</dl><h2>{esc(d["summary_title"])}</h2>{overview}</div>{sections}
<section id="sources"><div class="section-no">附录</div><h2>资料来源</h2><p>{esc(d["boundary"])}</p><details id="list"><summary>查看全部 {len(sources)} 条来源</summary><ol>{refs}</ol></details></section>
<footer>GTM Lens　·　{kind}<a href="#top">回页首 ↑</a></footer></main></div><script>{js}</script></body></html>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metrics", type=Path)
    parser.add_argument("--csv", type=Path, help="可选，按原表复算核对 JSON")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        data = read(args.input)
        results = read(args.metrics) if args.metrics else None
        if args.csv:
            check(results == audit(args.csv, data["mode"]), "原表复算与给定指标不同")
        save(
            args.output,
            render(data, results),
            args.force,
            [item for item in (args.input, args.metrics, args.csv) if item],
        )
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))
