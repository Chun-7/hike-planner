"""Fetch AMap v5 walking candidates for comparison, never as WGS84 GPX."""
import argparse
import json
import math
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def coordinate(text):
    try:
        lon, lat = map(float, text.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("请使用高德经度,纬度。") from exc
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise argparse.ArgumentTypeError("经纬度超出范围。")
    return f"{lon:.6f},{lat:.6f}"


def candidates(start, finish):
    key = os.environ.get("AMAP_WEB_SERVICE_KEY", "").strip()
    if not key:
        return {"status": "unavailable", "reason": "未配置高德 Web 服务 Key"}
    params = urlencode(dict(key=key, origin=start, destination=finish,
                            alternative_route=2, show_fields="cost,navi,polyline"))
    try:
        request = Request("https://restapi.amap.com/v5/direction/walking?" + params)
        with urlopen(request, timeout=12) as response:
            result = json.load(response)
        if result.get("status") != "1":
            return {"status": "unavailable", "reason": "高德服务未返回有效方案"}
        paths = []
        for path in result["route"].get("paths", [])[:2]:
            steps = path.get("steps", [])
            distance = float(path["distance"])
            if not steps or not math.isfinite(distance) or distance <= 0:
                continue
            if not all(step.get("polyline") for step in steps):
                continue
            types = [str(step.get("navi", {}).get("walk_type", "")) for step in steps]
            mixed = any(code in {"10", "14", "15", "16", "30"} for code in types)
            paths.append({"metres": distance, "mixed_transport": mixed,
                          "steps": [{"road": s.get("road_name", ""), "type": code,
                                     "polyline": s["polyline"]} for s, code in zip(steps, types)]})
        return {"status": "candidates" if paths else "no_geometry", "crs": "GCJ-02",
                "order": "lon,lat", "paths": paths}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {"status": "unavailable", "reason": "网络或高德步行响应异常"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="仅查询高德步行候选，需独立核验步道和通行情况。")
    parser.add_argument("origin", type=coordinate, help="公开起点，高德经度,纬度")
    parser.add_argument("destination", type=coordinate, help="公开终点，高德经度,纬度")
    args = parser.parse_args()
    print(json.dumps(candidates(args.origin, args.destination), ensure_ascii=False))
