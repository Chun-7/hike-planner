import json
import math
import time
from bisect import bisect_right
from itertools import accumulate, pairwise
from statistics import median
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


TERRAIN_SOURCE = "SRTM 30 米地形估算"


def sample_profile(points, distances, spacing):
    cumulative = [0.0, *accumulate(distances)]
    total = cumulative[-1]
    steps = max(1, math.ceil(total / spacing))
    samples = []
    for index in range(steps + 1):
        position = total * index / steps
        if index in (0, steps):
            point = points[0 if index == 0 else -1]
            samples.append((point.latitude, point.longitude, point.elevation))
            continue
        right = bisect_right(cumulative, position)
        left = right - 1
        fraction = (position - cumulative[left]) / distances[left]
        a, b = points[left], points[right]
        longitude_delta = (b.longitude - a.longitude + 180) % 360 - 180
        longitude = (a.longitude + longitude_delta * fraction + 180) % 360 - 180
        height = None
        if a.elevation is not None and b.elevation is not None:
            height = a.elevation + (b.elevation - a.elevation) * fraction
        samples.append((a.latitude + (b.latitude - a.latitude) * fraction, longitude, height))
    return samples


class Terrain:
    def __init__(self):
        self.cache = {}
        self.last_request = None
        self.failed = False

    def sample(self, samples):
        keys = [(round(lat, 6), round(lon, 6)) for lat, lon, _ in samples]
        missing = list(dict.fromkeys(key for key in keys if key not in self.cache))
        for offset in range(0, len(missing), 80):
            if self.failed:
                break
            batch = missing[offset:offset + 80]
            locations = "|".join(f"{lat},{lon}" for lat, lon in batch)
            request = Request(
                "https://api.opentopodata.org/v1/srtm30m?" + urlencode({"locations": locations}),
                headers={"User-Agent": "hike-planner/2 (public trail elevation)"},
            )
            if self.last_request is not None:
                time.sleep(max(0.0, 1.05 - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            try:
                with urlopen(request, timeout=10) as response:
                    payload = json.load(response)
                rows = payload["results"]
                if payload["status"] != "OK" or len(rows) != len(batch):
                    raise ValueError("Incomplete terrain response")
                for key, item in zip(batch, rows, strict=True):
                    height = item["elevation"]
                    self.cache[key] = height if isinstance(height, (int, float)) and math.isfinite(height) else None
            except (URLError, OSError, ValueError, KeyError, TypeError):
                self.failed = True
        return [self.cache.get(key) for key in keys]


def ascent_between(heights, noise):
    smoothed = [heights[0], *(median(heights[i - 1:i + 2]) for i in range(1, len(heights) - 1)), heights[-1]]
    filtered = [smoothed[0]]
    filtered.extend(value for value in smoothed[1:-1] if abs(value - filtered[-1]) >= noise)
    filtered.append(smoothed[-1])
    return sum(max(0, b - a) for a, b in pairwise(filtered))
