from __future__ import annotations

import argparse
import json
import math
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from elevations import TERRAIN_SOURCE, Terrain, ascent_between, sample_profile
from itinerary import build_reports
from map_context import KIND_LABELS, read_osm


@dataclass(frozen=True)
class Point:
    latitude: float
    longitude: float
    elevation: float | None = None
    time: datetime | None = None

    def coordinates(self) -> list[float]:
        return [self.latitude, self.longitude]


@dataclass(frozen=True)
class Route:
    name: str
    kind: str
    segments: list[list[Point]]


@dataclass(frozen=True)
class Stats:
    distance: float
    ascent: float | None
    seconds: float | None
    low: float | None
    high: float | None
    elevation_sources: tuple[str, ...]


def read_point(element: ET.Element) -> Point:
    try:
        latitude = float(element.attrib["lat"])
        longitude = float(element.attrib["lon"])
    except (KeyError, ValueError) as error:
        raise ValueError("GPX 存在缺失或无效的经纬度。") from error
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("GPX 存在超出有效范围的经纬度。")

    elevation = None
    if value := element.findtext("{*}ele"):
        try:
            height = float(value)
            if math.isfinite(height):
                elevation = height
        except ValueError:
            pass

    timestamp = None
    if value := element.findtext("{*}time"):
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            if parsed.utcoffset() is not None:
                timestamp = parsed
        except ValueError:
            pass
    return Point(latitude, longitude, elevation, timestamp)


def parse_gpx(path: Path, track_index: int | None) -> tuple[Route, list[dict]]:
    root = ET.parse(path).getroot()
    if root.tag.rsplit("}", 1)[-1] != "gpx":
        raise ValueError("文件不是 GPX。")

    candidates = []
    for track in root.findall("{*}trk"):
        segments = [segment.findall("{*}trkpt") for segment in track.findall("{*}trkseg")]
        segments = [segment for segment in segments if len(segment) >= 2]
        if segments:
            candidates.append((track, "轨迹", segments))

    if not candidates:
        for route in root.findall("{*}rte"):
            points = route.findall("{*}rtept")
            if len(points) >= 2:
                candidates.append((route, "路线点连线", [points]))

    if not candidates:
        raise ValueError("GPX 中至少需要一段包含两个点的轨迹或路线。")
    if track_index is not None and type(track_index) is not int:
        raise ValueError("track_index 必须是整数。")
    if track_index is None and len(candidates) > 1:
        names = [f"{i}. {node.findtext('{*}name') or kind}"
                 for i, (node, kind, _) in enumerate(candidates, 1)]
        raise ValueError("GPX 有多条候选，请使用 --track-index 选定一条。\n" + "\n".join(names))

    index = 1 if track_index is None else track_index
    if not 1 <= index <= len(candidates):
        raise ValueError(f"--track-index 的有效范围为 1 到 {len(candidates)}。")
    element, kind, segments = candidates[index - 1]
    name = " ".join((element.findtext("{*}name") or path.stem).split()) or "户外行程"
    route = Route(name, kind, [[read_point(point) for point in segment] for segment in segments])
    waypoint_kinds = {
        "ticket": "ticket", "检票口": "ticket",
        "lodging": "lodging", "住宿": "lodging", "hotel": "lodging",
        "temple": "temple", "寺庙": "temple",
        "viewpoint": "viewpoint", "观景点": "viewpoint", "打卡点": "viewpoint",
    }
    waypoints = []
    for point in root.findall("{*}wpt"):
        kind = waypoint_kinds.get(clean(point.findtext("{*}type") or point.findtext("{*}sym")).lower())
        name = clean(point.findtext("{*}name"))
        if kind and name:
            waypoints.append({"name": name, "point": read_point(point).coordinates(), "kind": kind})
    return route, waypoints


def distance_between(a: Point, b: Point) -> float:
    latitude_a, latitude_b = math.radians(a.latitude), math.radians(b.latitude)
    delta_latitude = latitude_b - latitude_a
    delta_longitude = math.radians(b.longitude - a.longitude)
    value = (math.sin(delta_latitude / 2) ** 2
             + math.cos(latitude_a) * math.cos(latitude_b) * math.sin(delta_longitude / 2) ** 2)
    return 6_371_008.8 * 2 * math.asin(math.sqrt(min(1.0, value)))


def measure(points: list[Point], terrain: Terrain | None) -> Stats:
    distances = [distance_between(a, b) for a, b in pairwise(points)]
    total = sum(distances)
    heights, source, noise = [], None, 4
    if all(point.elevation is not None for point in points):
        heights = [height for _, _, height in sample_profile(points, distances, 20)]
        source = "GPX 海拔"
    elif terrain is not None and total > 0:
        heights = terrain.sample(sample_profile(points, distances, max(35, total / 440)))
        source, noise = TERRAIN_SOURCE, 8
    complete = bool(heights) and all(value is not None for value in heights)
    ascent = ascent_between(heights, noise) if complete else None

    seconds = None
    timestamps = [point.time for point in points if point.time is not None]
    if points[0].time and points[-1].time and all(a <= b for a, b in pairwise(timestamps)):
        elapsed = (points[-1].time - points[0].time).total_seconds()
        if elapsed > 0:
            seconds = elapsed
    return Stats(total, ascent, seconds, min(heights) if complete else None,
                 max(heights) if complete else None, (source,) if complete else ())


def totals(stats: list[Stats]) -> Stats:
    ascents = [item.ascent for item in stats if item.ascent is not None]
    durations = [item.seconds for item in stats if item.seconds is not None]
    lows = [item.low for item in stats if item.low is not None]
    highs = [item.high for item in stats if item.high is not None]
    return Stats(
        sum(item.distance for item in stats),
        sum(ascents) if len(ascents) == len(stats) else None,
        sum(durations) if len(durations) == len(stats) else None,
        min(lows, default=None) if len(lows) == len(stats) else None,
        max(highs, default=None) if len(highs) == len(stats) else None,
        tuple(dict.fromkeys(source for item in stats for source in item.elevation_sources)),
    )


def display(stats: Stats) -> dict:
    time = "待核实"
    if stats.seconds is not None:
        hours, minutes = divmod(round(stats.seconds / 60), 60)
        time = f"{hours} 小时 {minutes} 分" if hours else f"{minutes} 分" if minutes else "不足 1 分"
    return {
        "km": stats.distance / 1000, "gain": stats.ascent, "high": stats.high,
        "distance": f"{stats.distance / 1000:.2f} 公里",
        "ascent": f"{stats.ascent:.0f} 米" if stats.ascent is not None else "待核实",
        "time": time,
        "altitude": f"{stats.low:.0f}–{stats.high:.0f} 米" if stats.low is not None else "",
        "elevation_sources": list(stats.elevation_sources),
    }


def coordinate_label(point: Point) -> str:
    return f"{point.latitude:.5f}°，{point.longitude:.5f}°（纬度，经度）"


STATUS = {"open": "开放已核实", "restricted": "限制通行", "pending": "开放待核实", "closed": "封闭"}
ENDPOINT_TOLERANCE_METRES = 150
SEGMENT_TOLERANCE_METRES = 30


class IncompleteRoute(ValueError):
    pass


def clean(value):
    return " ".join(str(value or "").split())


def source_url(value):
    address = clean(value)
    parts = urlsplit(address)
    if re.search(r"(?:^|[?&])(?:key|api_key|apikey|access_token|jscode|signature|token)=", address, re.I):
        return ""
    return address if (parts.scheme in {"https", "http"} and parts.hostname and parts.username is None
                       and not re.search(r'[\s<>"()\\]', address)) else ""


def read_coordinates(coordinates):
    if not isinstance(coordinates, (list, tuple)) or len(coordinates) != 2:
        raise ValueError("坐标需要使用 [纬度, 经度] 格式。")
    lat, lon = map(float, coordinates)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("经纬度超出范围。")
    return [lat, lon]


def prepare_points(points):
    result = []
    for point in points:
        name = clean(point.get("name"))
        category = point.get("kind", "place")
        if name and category in KIND_LABELS:
            result.append({"name": name, "point": read_coordinates(point.get("point")), "kind": category,
                           "detail": clean(point.get("detail")), "source": source_url(point.get("source"))})
    return result


def check_coverage(config, route):
    if route.kind != "轨迹":
        raise IncompleteRoute("路线只有路线点连线，仍需完整实走或公开步道几何。")
    for key, recorded in (("start", route.segments[0][0]), ("finish", route.segments[-1][-1])):
        if not clean(config.get(key)) or config.get(f"{key}_point") is None:
            raise IncompleteRoute("需要可核实的正式起终点名称和位置。")
        expected = Point(*read_coordinates(config[f"{key}_point"]))
        if distance_between(expected, recorded) > ENDPOINT_TOLERANCE_METRES:
            label = "起点" if key == "start" else "终点"
            raise IncompleteRoute(f"轨迹没有连接到所列的{label}，可能只覆盖部分线路。")
    if any(distance_between(a[-1], b[0]) > SEGMENT_TOLERANCE_METRES for a, b in pairwise(route.segments)):
        raise IncompleteRoute("轨迹段之间有未连接的缺口，不能判定为全程徒步。")
    if any(len(segment) == 2 and distance_between(*segment) > 500 for segment in route.segments):
        raise IncompleteRoute("长路段仅有两个端点，无法核实实际山路走向。")


def schedule(days, stats):
    if not isinstance(days, list):
        raise ValueError("days 必须是每日安排数组。")
    if not days:
        return []
    explicit = any(isinstance(day, dict) and "segments" in day for day in days)
    result, used = [], []
    for day in days:
        note = clean(day.get("text")) if isinstance(day, dict) else clean(day)
        if not note or not isinstance(day, (str, dict)):
            raise ValueError("每天须填写 text 行程安排。")
        indices = day.get("segments") if isinstance(day, dict) else None
        if explicit:
            if not isinstance(indices, list) or any(type(i) is not int or not 1 <= i <= len(stats) for i in indices):
                raise ValueError("每一天的 segments 需按行走顺序填写有效的路段编号，从 1 开始。")
            used.extend(indices)
        elif len(days) == 1:
            indices = list(range(1, len(stats) + 1))
        if indices is not None:
            daily = totals([stats[i-1] for i in indices])
            row = {"km": daily.distance / 1000, "gain": daily.ascent}
        else:
            row = {"km": None, "gain": None}
        result.append({**row, "text": note, "indices": indices})
    if explicit and used != list(range(1, len(stats) + 1)):
        raise ValueError("分日安排须按顺序覆盖全部轨迹段，不能重复、遗漏或打乱顺序。")
    return result


def annotations(items, default_label=""):
    result = []
    for entry in items:
        if isinstance(entry, str):
            entry = {"text": entry}
        if clean(entry.get("text")):
            result.append({"text": clean(entry["text"]), "label": clean(entry.get("label")) or default_label,
                           "source_label": clean(entry.get("source_label")), "source": source_url(entry.get("source")),
                           "recheck": clean(entry.get("recheck"))})
    return result


def prepare_route(config, directory, terrain, color, metadata, scope):
    if scope == "complete":
        if config.get("coverage") != "complete":
            raise IncompleteRoute("没有核实从正式起点到公开终点的完整步道路网。")
        if not source_url(config.get("route_source")) and config.get("source_type") != "user_gpx":
            raise IncompleteRoute("缺少可核验的全程路线来源。")
        if not clean(config.get("gpx")):
            raise IncompleteRoute("缺少完整的 GPX 轨迹。")
    path = directory / config["gpx"]
    try:
        route, gpx_points = parse_gpx(path, config.get("track_index"))
    except (OSError, ValueError, ET.ParseError) as error:
        if scope != "complete":
            raise
        detail = f"无法读取或解析 {path.name}。" if isinstance(error, (OSError, ET.ParseError)) else clean(error)
        raise IncompleteRoute(detail) from error
    if scope == "complete":
        check_coverage(config, route)
    stats = [measure(points, terrain) for points in route.segments]
    summary = totals(stats)
    if summary.distance <= 0:
        raise IncompleteRoute(f"{route.name}没有可绘制的移动轨迹。")
    start, finish = route.segments[0][0], route.segments[-1][-1]
    name = clean(config.get("name")) or route.name
    start_name = clean(config.get("start")) or "起点"
    end_name = clean(config.get("finish")) or "终点"
    points = prepare_points(config.get("points", []))
    points += [point for point in gpx_points if not any(
        p["name"] == point["name"] and p["point"] == point["point"] for p in points
    )]
    if config.get("start_kind") == "ticket" and config.get("start_point") is not None:
        ticket = {"name": start_name, "point": read_coordinates(config["start_point"]), "kind": "ticket"}
        if not any(point["kind"] == "ticket" and point["name"] == start_name for point in points):
            points.append(ticket)
    names = config.get("segments", [])
    if names and len(names) != len(route.segments):
        raise ValueError(f"{name}的 segments 名称数需要与 GPX 轨迹段数一致。")
    via = config.get("via", [])
    if not isinstance(via, list):
        raise ValueError("via 应为按行进顺序排列的地名数组。")
    if not via and len(names) > 1:
        stops = [re.split(r"→|至", clean(n)) for n in names]
        if all(len(pair) == 2 for pair in stops):
            via = [pair[-1] for pair in stops[:-1]]
    return {
        "via": [clean(item) for item in via if clean(item)], "approach": clean(config.get("approach")),
        "reason": clean(config.get("reason")), "subtitle": clean(config.get("subtitle")),
        "source_label": clean(config.get("source_label")),
        "sources": [{"label": clean(ref.get("label")) or "步道资料", "url": source_url(ref.get("url"))}
                    for ref in config.get("sources", []) if source_url(ref.get("url"))],
        **metadata, "name": name, "kind": route.kind, "file": path.name, "color": color,
        "start": start_name if config.get("start") else coordinate_label(start),
        "finish": end_name if config.get("finish") else coordinate_label(finish),
        "route_source": source_url(config.get("route_source")),
        "schedule": schedule(config.get("days", []), stats),
        "estimated": clean(config.get("estimated")), "cutoff": clean(config.get("cutoff")),
        "overview": clean(config.get("overview")),
        "summary": display(summary),
        "segments": [
            {**display(stat), "label": clean(names[i - 1]) if names else f"第 {i} 段",
             "path": [point.coordinates() for point in trail]}
            for i, (stat, trail) in enumerate(zip(stats, route.segments, strict=True), 1)
        ],
        "points": points,
        "lodging": [
            {key: source_url(hotel.get(key)) if key == "source" else clean(hotel.get(key))
             for key in ("stop", "name", "condition", "arrival", "price", "checked_at", "source")}
            for hotel in config.get("lodging", []) if hotel.get("stop") or hotel.get("name")
        ],
    }


def assemble(config, directory, terrain, demo):
    candidates = config.get("routes")
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 2:
        raise ValueError("routes 需要包含一条或两条候选路线。")
    scope = config.get("scope", "complete")
    if scope not in {"complete", "section", "import"}:
        raise ValueError("scope 只能是 complete、section 或 import。")
    if scope != "complete" and len(candidates) != 1:
        raise ValueError("指定局部路段或导入预览时，请提供一条路线。")
    result = {"routes": [], "blocked": [], "incomplete": [], "demo": demo, "scope": scope}
    for candidate in candidates:
        state = candidate.get("status", "pending")
        if state not in STATUS:
            raise ValueError("status 只能是 open、restricted、pending 或 closed。")
        source = source_url(candidate.get("status_source"))
        if state in {"open", "restricted"} and not (source and clean(candidate.get("checked_at")) and config.get("date")):
            state = "pending"
        metadata = {
            "status": STATUS[state], "notice": clean(candidate.get("notice")),
            "status_source": source, "checked_at": clean(candidate.get("checked_at")),
        }
        if state == "closed":
            result["blocked"].append({**metadata, "name": clean(candidate.get("name")) or "指定路线"})
            continue
        try:
            route = prepare_route(
                candidate, directory, terrain, ("red", "blue")[len(result["routes"])], metadata, scope
            )
        except IncompleteRoute as error:
            result["incomplete"].append({"name": clean(candidate.get("name")) or "候选路线",
                                         "notice": str(error), "source": source_url(candidate.get("route_source"))})
            continue
        if existing := result["routes"]:
            def flattened(r):
                points = []
                for segment in r["segments"]:
                    for pt in segment["path"]:
                        if not points or points[-1] != pt:
                            points.append(pt)
                return points
            paths, other = flattened(route), flattened(existing[0])
            if paths == other or paths == other[::-1]:
                continue
        result["routes"].append(route)

    anchors = [point for route in result["routes"] for point in route["points"]]
    for route in result["routes"]:
        anchors.extend({"name": route["name"], "point": segment["path"][0]} for segment in route["segments"])
        anchors.append({"name": route["name"], "point": route["segments"][-1]["path"][-1]})
    osm = config.get("osm_file")
    layers, nearby, place_labels = read_osm(directory / osm if osm and anchors else None, anchors)
    tips = annotations(config.get("tips", []), "行前提醒")
    labels = {item["label"] for item in tips}
    if not any("温度" in label or "保暖" in label for label in labels):
        tips.append({"label": "温度与保暖", "text": "出发前查沿线及最高点预报，按低温和风力准备保暖层。"})
    if not any("封路" in label or "管控" in label for label in labels):
        tips.append({"label": "封路与管控", "text": "出发前一晚和当日复查管理方通知，遇封闭按现场指引调整。"})
    if routes := result["routes"]:
        if not any("导航" in label for label in labels):
            tips.append({"label": "离线导航", "text": "提前保存离线地图与核实过的轨迹，按现场标识通行。"})
        if sum(bool(r["reason"]) for r in routes) > 1:
            raise ValueError("两条路线中最多为一条填写推荐理由 reason。")
    destination = clean(config.get("destination")) or clean(config.get("title")).split("·")[0].strip()
    dates = re.split(r"\s*(?:至|~|—|–)\s*", clean(config.get("date")))
    period = 0
    if dates[0]:
        try:
            parsed_dates = [datetime.strptime(d, "%Y-%m-%d").date() for d in dates]
        except ValueError as exc:
            raise ValueError("date 应为有效的出发日期 YYYY-MM-DD。") from exc
        if len(dates) > 2 or parsed_dates[-1] < parsed_dates[0]:
            raise ValueError("起止日期范围有误。")
        if len(dates) == 2:
            period = (parsed_dates[1] - parsed_dates[0]).days + 1
            if any(len(r["schedule"]) > period for r in result["routes"]):
                raise ValueError("分日行程超过了给定的日期范围。")
        dates[0] = parsed_dates[0].isoformat()
    return {
        "destination": destination, "style": clean(config.get("style")),
        "context": clean(config.get("context")) if result["routes"] else "",
        "preparation": annotations(config.get("preparation", [])) if result["routes"] else [],
        **result, "title": clean(config.get("title")) or (
            result["routes"][0]["name"] if len(result["routes"]) == 1 else "户外徒步行程"
        ),
        "date": dates[0], "period": period, "basemap": layers, "nearby": nearby,
        "osm": any(layers.values()) or bool(nearby or place_labels), "place_labels": place_labels,
        "kinds": KIND_LABELS, "tips": tips,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="为一条或两条户外路线生成精简行程及交互地图。")
    parser.add_argument("gpx", nargs="?", type=Path)
    parser.add_argument("--plan", type=Path, help="将候选、开放状态和补充信息作为 JSON 输入")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--track-index", type=int, help="从 1 开始的候选轨迹索引")
    parser.add_argument("--demo", action="store_true", help="标记输出为演示")
    parser.add_argument("--terrain", action="store_true", help="为公开路线向 Open Topo Data 查询缺失高程")
    parser.add_argument("--inline-map", type=Path, help="将同一张地图另存为聊天可嵌入的片段")
    args = parser.parse_args()

    try:
        if (args.plan is None) == (args.gpx is None) or (args.plan and args.track_index is not None):
            raise ValueError("请提供一个 GPX 或一个 --plan；方案内轨迹使用自己的 track_index。")
        if args.plan:
            config = json.loads(args.plan.read_text(encoding="utf-8-sig"))
            directory = args.plan.resolve().parent
        else:
            config = {"scope": "import", "routes": [{"gpx": str(args.gpx.resolve()), "track_index": args.track_index}]}
            directory = Path.cwd()
        target = args.output_dir.absolute()
        if target.exists():
            raise ValueError(f"输出目录已存在，请指定一个新目录。{target}")
        if args.inline_map and args.inline_map.exists():
            raise ValueError(f"聊天地图输出已存在。{args.inline_map}")
        terrain = Terrain() if args.terrain else None
        data = assemble(config, directory, terrain, args.demo)
        itinerary, route_map, inline_map = build_reports(data)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, prefix=".hike-report-") as temporary:
            report = Path(temporary) / "report"
            report.mkdir()
            (report / "行程.md").write_text(itinerary, encoding="utf-8")
            (report / "轨迹地图.html").write_text(route_map, encoding="utf-8")
            report.rename(target)
        if args.inline_map:
            with args.inline_map.open("x", encoding="utf-8") as output:
                output.write(inline_map)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, ET.ParseError) as error:
        parser.error(str(error))

    print(target, flush=True)


if __name__ == "__main__":
    main()
