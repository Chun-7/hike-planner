from math import cos, hypot, radians
from xml.etree import ElementTree as ET


KIND_LABELS = {
    "ticket": "检票口",
    "temple": "寺庙",
    "viewpoint": "打卡点",
    "lodging": "住宿",
}


def classify(tags):
    name = tags.get("name", "")
    if tags.get("amenity") == "place_of_worship" and (
        tags.get("religion") in {"buddhist", "taoist"} or name.endswith(("寺", "禅院", "道观"))
    ):
        return "temple"
    if tags.get("tourism") in {"viewpoint", "attraction"}:
        return "viewpoint"
    if tags.get("tourism") in {"hotel", "hostel", "guest_house", "alpine_hut"}:
        return "lodging"
    if "检票" in name and tags.get("barrier") in {"gate", "turnstile", "lift_gate"}:
        return "ticket"
    return None


def metres(a, b):
    longitude = (a[1] - b[1] + 180) % 360 - 180
    return 111195 * hypot(a[0] - b[0], longitude * cos(radians((a[0] + b[0]) / 2)))


def read_osm(path, checkpoints):
    layers = {"forest": [], "meadow": [], "built": [], "lake": [], "water": [], "roads": [], "paths": []}
    if path is None:
        return layers, [], []
    root = ET.parse(path).getroot()
    if root.tag != "osm":
        raise ValueError("osm_file 需要是公开地图的 OSM XML 文件。")
    nodes = {node.get("id"): [float(node.get("lat")), float(node.get("lon"))]
             for node in root.findall("node")}
    candidates, labels = [], []

    for node in root.findall("node"):
        tags = {tag.get("k"): tag.get("v") for tag in node.findall("tag")}
        tags["name"] = tags.get("name:zh") or tags.get("name", "")
        if tags.get("name") and (kind := classify(tags)):
            candidates.append({"name": tags["name"], "point": nodes[node.get("id")], "kind": kind,
                               "source": f"https://www.openstreetmap.org/node/{node.get('id')}"})
        if tags.get("name") and (tags.get("place") in {"town", "village", "hamlet", "locality"}
                                 or tags.get("natural") in {"peak", "saddle"}):
            labels.append({"name": tags["name"], "point": nodes[node.get("id")]})

    for way in root.findall("way"):
        tags = {tag.get("k"): tag.get("v") for tag in way.findall("tag")}
        tags["name"] = tags.get("name:zh") or tags.get("name", "")
        refs = [ref.get("ref") for ref in way.findall("nd")]
        if any(ref not in nodes for ref in refs):
            continue
        coordinates = [nodes[ref] for ref in refs]
        if len(coordinates) < 2:
            continue
        highway = tags.get("highway")
        closed = coordinates[0] == coordinates[-1] and len(coordinates) > 3
        land, natural = tags.get("landuse"), tags.get("natural")
        if closed and natural == "water":
            layers["lake"].append(coordinates)
        elif closed and (land == "forest" or natural == "wood"):
            layers["forest"].append(coordinates)
        elif closed and (land in {"meadow", "grass", "farmland"} or natural in {"grassland", "scrub"}):
            layers["meadow"].append(coordinates)
        elif closed and land in {"residential", "commercial"}:
            layers["built"].append(coordinates)
        elif highway in {"path", "footway", "steps", "track", "pedestrian"}:
            layers["paths"].append(coordinates)
        elif highway in {"primary", "secondary", "tertiary", "residential", "unclassified", "service"}:
            layers["roads"].append(coordinates)
        elif tags.get("waterway") in {"river", "stream", "canal"}:
            layers["water"].append(coordinates)
        if tags.get("name") and (kind := classify(tags)):
            latitude, longitude = (sum(values) / len(values) for values in zip(*coordinates))
            candidates.append({"name": tags["name"], "point": [latitude, longitude], "kind": kind,
                               "source": f"https://www.openstreetmap.org/way/{way.get('id')}"})

    result, used = [], set()
    for anchor in checkpoints:
        nearest = sorted((metres(anchor["point"], point["point"]), index)
                         for index, point in enumerate(candidates) if point["name"] != anchor["name"])
        count = 0
        for distance, index in nearest:
            if distance > 750 or count == 3:
                break
            point = candidates[index]
            name_key = (point["name"], round(point["point"][0], 3), round(point["point"][1], 3))
            if name_key not in used:
                used.add(name_key)
                result.append(point)
                count += 1
    return layers, result, labels
