"""Render the same three sections in Markdown and standalone HTML."""
from __future__ import annotations

from datetime import date, timedelta
from html import escape
from itertools import zip_longest
import json
from pathlib import Path
import re


def calendar_day(raw):
    try:
        return date.fromisoformat(raw)
    except (TypeError, ValueError):
        return None


def trip_line(data):
    start = calendar_day(data["date"])
    n = data["period"] or max((len(route["schedule"]) for route in data["routes"]), default=0)
    label = data["date"] or "日期待定"
    if start:
        label = f"{start.year} 年 {start.month} 月 {start.day} 日"
        if n > 1:
            end = start + timedelta(days=n - 1)
            label += "—"
            if start.year != end.year:
                label += f"{end.year} 年 "
            if start.month != end.month or start.year != end.year:
                label += f"{end.month} 月 "
            label += f"{end.day} 日"
    duration = (f"{n} 天 {n - 1} 晚" if n > 1 else "1 天") if n else ""
    return "｜".join(filter(None, (label, duration, data["style"])))


def day_label(start, index):
    if not start:
        return f"第 {index + 1} 天"
    return (start + timedelta(days=index)).strftime("%m.%d")


def metrics(values):
    km = values.get("km")
    ascent = values.get("gain")
    distance = "待核实" if km is None else ("<0.1 km" if 0 < km < .05 else f"{km:.1f} km")
    return distance, "待核实" if ascent is None else f"{ascent:.0f} m"


def chain(route):
    parts = [route["approach"], route["start"], *route["via"], route["finish"]]
    if not route["via"] and route["start"] == route["finish"]:
        parts[-1] = "返回" + route["finish"]
    return " → ".join(filter(None, parts))


def same_day_plan(primary, first, alternate, second):
    if first["indices"] is None or second["indices"] is None or first["text"] != second["text"]:
        return False
    return [primary["segments"][i - 1]["path"] for i in first["indices"]] == [
        alternate["segments"][i - 1]["path"] for i in second["indices"]
    ]


def render(data, web):
    out = []

    def text(value):
        safe = escape(str(value), quote=web)
        if web:
            return safe
        return re.sub(r"([\\\x60*_\[\]{}|])", r"\\\1", safe)

    def bold(value):
        return f"<strong>{text(value)}</strong>" if web else f"**{text(value)}**"

    def link(label, url):
        if not url:
            return ""
        if web:
            return f'<a href="{escape(url, quote=True)}" rel="noopener noreferrer">{text(label)}</a>'
        return f"[{text(label)}]({url})"

    def heading(value):
        out.append(f"<h2>{text(value)}</h2>" if web else "## " + text(value))

    def paragraph(body):
        if body:
            out.append(f"<p>{body}</p>" if web else body)

    def bullets(items):
        if items:
            out.append("<ul>" + "".join(f"<li>{s}</li>" for s in items) + "</ul>" if web
                       else "\n".join(f"- {s}" for s in items))

    def table(headers, rows, kind):
        if web:
            head = "".join(f'<th scope="col">{h}</th>' for h in headers)
            body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows)
            out.append(f'<table class="{kind}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
        else:
            align = ["---" if i < (1 if kind == "comparison" else 2) else "---:" for i in range(len(headers))]
            out.append("\n".join("| " + " | ".join(row) + " |" for row in [headers, align, *rows]))

    def sourced(item):
        detail = " ".join(filter(None, [item.get("text"), item.get("recheck")]))
        label = bold(item["label"]) + "　" if item.get("label") else ""
        return label + text(detail) + (" " + link(item.get("source_label") or "来源", item["source"])
                                        if item.get("source") else "")

    routes = data["routes"]
    start = calendar_day(data["date"])
    heading("一、" + data["destination"] + "徒步路线与行程")
    paragraph(bold(trip_line(data)))
    if data["demo"]:
        paragraph(bold("演示轨迹") + "　仅供演示，不用于导航。")
    if data["scope"] != "complete":
        paragraph(bold("导入轨迹预览" if data["scope"] == "import" else "指定局部路段")
                  + "　只统计所给轨迹，未确认全程通行条件。")
    for r in data["blocked"] + data["incomplete"]:
        reason = " · ".join(filter(None, (r["notice"], r.get("checked_at"))))
        paragraph(bold(r["name"] + ("已封闭" if "status" in r else "全程待核实"))
                  + "　" + text(reason) + " " + link("依据", r.get("status_source") or r.get("source")))
    if not routes:
        paragraph(bold("当前没有可推荐的完整路线。"))
    if data["context"]:
        paragraph(text(data["context"]))
    if routes:
        icons = ["🔴", "🔵"]
        rec = next((i for i, r in enumerate(routes) if r["reason"]), None)
        if rec is not None and data["scope"] == "complete":
            prefix = {"开放待核实": "确认通行后，", "限制通行": "满足通行限制后，"}.get(routes[rec]["status"], "")
            paragraph(text(prefix) + bold("推荐" + ("红线" if rec == 0 else "蓝线")) + "。" + text(routes[rec]["reason"]))
        rows = []
        for i, route in enumerate(routes):
            distance, climb = metrics(route["summary"])
            rows.append([icons[i] + " " + text(route["name"]), bold(distance), bold(climb),
                         text(route["estimated"] or "待核实")])
        table(["路线", "徒步距离", "累计爬升", "预计用时"], rows, "comparison")
        heights = [route["summary"]["high"] for route in routes]
        if all(value is not None for value in heights):
            if len(heights) == 1 or round(heights[0]) == round(heights[1]):
                altitude = "最高海拔约 " + bold(f"{heights[0]:.0f} 米")
            else:
                altitude = "，".join(label + "最高约 " + bold(f"{value:.0f} 米")
                                  for label, value in zip(("红线", "蓝线"), heights))
        else:
            altitude = "，".join(label + ("最高海拔待核实" if value is None else "最高约 " + bold(f"{value:.0f} 米"))
                                for label, value in zip(("红线", "蓝线"), heights))
        sources = list(dict.fromkeys(s for route in routes for s in route["summary"]["elevation_sources"]))
        height_note = ("。高程来自 " + text("、".join(sources))) if sources else ""
        if any("SRTM" in s for s in sources):
            height_note += "，陡坡和峡谷的爬升可能有偏差"
        paragraph(altitude + height_note + "。")

        for i, route in enumerate(routes):
            label = ("红线" if i == 0 else "蓝线") + "｜" + (route["subtitle"] or route["name"])
            if i == rec and data["scope"] == "complete":
                label += "，推荐"
            paragraph(icons[i] + " " + bold(label))
            paragraph(text(chain(route)))
            if route["kind"] == "路线点连线":
                paragraph("仅有 GPX 路线点，点间连线不能用于导航。")
            if route["overview"]:
                paragraph(text(route["overview"]))
            if not route["estimated"] and route["summary"]["time"] != "待核实":
                paragraph("原轨迹记录用时 " + text(route["summary"]["time"]) + "，仅供参考。")
            if route["cutoff"]:
                paragraph(bold("折返与下撤") + "　" + text(route["cutoff"]))

        rows = []
        for j, days in enumerate(zip_longest(*(route["schedule"] for route in routes))):
            for i, day in enumerate(days):
                if day is None:
                    continue
                label = day_label(start, j)
                if len(routes) > 1:
                    label += " " + icons[i]
                detail = day["text"]
                if i == 1 and days[0] is not None and same_day_plan(routes[0], days[0], routes[i], day):
                    detail = "与红线当天安排相同。"
                distance, climb = metrics(day)
                rows.append([text(label), text(detail), text(distance), text(climb)])
        if rows:
            table(["日期", "行程安排", "距离", "累计爬升"], rows, "schedule")

    prep = []
    for route in routes:
        for hotel in route["lodging"]:
            info = "，".join(filter(None, (hotel["name"], hotel["arrival"], hotel["condition"],
                                         hotel["price"], hotel["checked_at"])))
            prep.append(bold(hotel["stop"] or "住宿") + "　" + text(info) + " " + link("住宿参考", hotel["source"]))
    if routes:
        prep.extend(sourced(entry) for entry in data["preparation"])
        if not prep:
            prep.append("出发前确认入口、下撤方式及末班接驳时间。")
        paragraph(bold("住宿与提前准备"))
        bullets(list(dict.fromkeys(prep)))
    refs = {}
    for route in routes:
        for ref in route["sources"]:
            refs.setdefault(ref["url"], ref["label"])
        if route["route_source"]:
            refs.setdefault(route["route_source"], route["source_label"] or route["name"])
    if refs:
        paragraph(bold("路线依据") + "　" + " · ".join(link(label, url) for url, label in refs.items()))
    elif routes:
        paragraph(bold("路线依据") + "　导入的 GPX 轨迹")

    heading("二、徒步路线图")
    if web:
        out.append("@@MAP@@")
    elif routes:
        paragraph("[打开交互地图](轨迹地图.html)")
    else:
        paragraph("暂无可核实的完整路线，未绘制推测线路。")
    heading("三、Tip 注意事项")
    tips = []
    states = {}
    for r in routes:
        key = (r["status"], r["checked_at"], r["notice"], r["status_source"])
        states.setdefault(key, []).append("红线" if r["color"] == "red" else "蓝线")
    for (state, checked, notice, source), names in states.items():
        prefix = "" if len(names) == len(routes) else names[0] + " · "
        message = " · ".join(filter(None, [checked, state, notice]))
        tips.append(sourced({"label": prefix + "通行情况", "text": message, "source": source, "source_label": "查看依据"}))
    tips.extend(sourced(tip) for tip in data["tips"])
    bullets(list(dict.fromkeys(tips)))
    return "\n\n".join(out) + "\n"


def build_reports(data):
    assets = Path(__file__).resolve().parent.parent / "assets"
    template = (assets / "route-map.html").read_text(encoding="utf-8")
    # Keep private paths and irrelevant itinerary fields out of the interactive fragment.
    view = {key: data[key] for key in ("title", "basemap", "osm", "nearby", "place_labels", "kinds",
                                        "blocked", "incomplete", "demo", "scope")}
    view["routes"] = [{k: r[k] for k in ("name", "color", "status", "notice", "start", "finish", "segments", "points", "summary")}
                      for r in data["routes"]]
    raw = json.dumps(view, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    fragment = template.replace("@@DATA@@", raw)
    standalone = fragment.replace('data-inline="true"', 'data-inline="false"', 1)
    frame = (assets / "itinerary.html").read_text(encoding="utf-8")
    main = render(data, True).replace("\n\n@@MAP@@\n\n", "\n\n" + standalone + "\n\n", 1)
    parts = {"TITLE": escape(data["title"]), "MAIN": main,
             "SATELLITE": (assets / "satellite-map.js").read_text(encoding="utf-8")}
    page = re.sub(r"@@([A-Z_]+)@@", lambda m: parts[m[1]], frame)
    return render(data, False), page, fragment
