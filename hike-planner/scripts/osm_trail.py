"""Extract a contiguous, ordered walking relation from an existing OSM XML file."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET


def tags(element):
    return {tag.get("k"): tag.get("v") for tag in element.findall("tag")}


def walk(root, relation_id):
    rel = next((r for r in root.findall("relation") if r.get("id") == relation_id), None)
    if rel is None or tags(rel).get("route") not in {"hiking", "foot", "walking"}:
        raise ValueError("文件内找不到指定的徒步关系。")
    ways = {w.get("id"): w for w in root.findall("way")}
    nodes = {n.get("id"): n for n in root.findall("node")}
    chains = []
    for member in rel.findall("member"):
        if member.get("type") == "node":
            continue
        role = member.get("role", "")
        ref = member.get("ref")
        if member.get("type") != "way" or role not in {"", "forward", "backward"} or ref not in ways:
            raise ValueError(f"成员 {ref} 有分支、嵌套或缺失，需要单独核验。")
        way = ways[ref]
        meta = tags(way)
        if (not meta.get("highway") or meta.get("highway") in {"motorway", "motorway_link", "construction", "proposed"}
            or meta.get("foot", meta.get("access")) in {"no", "private"}):
            raise ValueError(f"路段 {ref} 的步行权限或类型待核实。")
        path = [n.get("ref") for n in way.findall("nd")]
        if len(path) < 2 or any(key not in nodes for key in path):
            raise ValueError(f"路段 {ref} 缺少完整节点。")
        versions = [path, path[::-1]] if not role else [path if role == "forward" else path[::-1]]
        if not chains:
            chains = versions
        else:
            chains = [line + part[1:] for line in chains for part in versions if line[-1] == part[0]]
            if not chains or len(chains) > 2:
                raise ValueError(f"路段 {ref} 不连续或方向有歧义，未补线。")
    if not chains:
        raise ValueError("关系内没有可用的步道路段。")
    if len(chains) > 1 and chains[0] != chains[1][::-1]:
        raise ValueError("关系内存在多种走向，需核实分支。")
    return tags(rel), [nodes[n] for n in chains[0]]


def main():
    parser = argparse.ArgumentParser(description="提取本地 OSM XML 中连续的徒步关系，不推断通行状态。")
    parser.add_argument("osm", type=Path)
    parser.add_argument("relation", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true", help="已核实允许反向通行时，按反向输出")
    args = parser.parse_args()
    try:
        meta, points = walk(ET.parse(args.osm).getroot(), str(args.relation))
        if args.reverse:
            points.reverse()
        top = ET.Element("gpx", version="1.1", creator="hike-planner", xmlns="http://www.topografix.com/GPX/1/1")
        info = ET.SubElement(top, "metadata")
        ET.SubElement(info, "desc").text = "© OpenStreetMap contributors, ODbL. Public map geometry, not a GPS recording."
        ET.SubElement(info, "link", href=f"https://www.openstreetmap.org/relation/{args.relation}")
        track = ET.SubElement(top, "trk")
        ET.SubElement(track, "name").text = meta.get("name:zh") or meta.get("name") or "OSM 徒步关系"
        segment = ET.SubElement(track, "trkseg")
        for point in points:
            ET.SubElement(segment, "trkpt", lat=point.attrib["lat"], lon=point.attrib["lon"])
        with args.output.open("xb") as stream:
            ET.ElementTree(top).write(stream, encoding="utf-8", xml_declaration=True)
        print(f"{len(points)} 个点。核对端点、方向、当季通行和实际入口后再用于规划。")
    except (OSError, KeyError, ValueError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
