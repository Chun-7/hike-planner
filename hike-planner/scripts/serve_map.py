"""Serve one generated map and the documented AMap security-code relay on loopback."""

import argparse
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import Request, urlopen


PROXY_PREFIX = "/_AMapService/"
SETTINGS_MARKER = "<!--HIKE_SATELLITE_CONFIG-->"


def main():
    parser = argparse.ArgumentParser(description="在本机浏览器打开徒步地图，可选高德卫星图。")
    parser.add_argument("map", type=Path, help="生成的轨迹地图.html")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    page = args.map.read_text(encoding="utf-8")
    if SETTINGS_MARKER not in page:
        parser.error("请选择本版生成的轨迹地图.html。")

    key = os.environ.get("AMAP_WEB_JS_KEY", "").strip()
    secret = os.environ.get("AMAP_JS_SECURITY_CODE", "").strip()
    if (key or secret) and (not re.fullmatch(r"[A-Za-z0-9]+", key) or not re.fullmatch(r"[A-Za-z0-9]+", secret)):
        parser.error("请同时配置高德 Web JS Key 和安全密钥，或同时留空以查看地形参考图。")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def reply(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def domain(self):
            return f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if self.headers.get("Host") != self.domain():
                self.send_error(403)
                return
            request = urlsplit(self.path)
            if request.path == "/":
                settings = ""
                if key:
                    config = json.dumps({"key": key, "serviceHost": "http://" + self.domain() + "/_AMapService"})
                    settings = '<script type="application/json" id="hike-satellite-settings">' + config + "</script>"
                self.reply(200, page.replace(SETTINGS_MARKER, settings, 1).encode("utf-8"), "text/html; charset=utf-8")
            elif key and request.path.startswith(PROXY_PREFIX):
                self.proxy(request)
            else:
                self.send_error(404)

        def proxy(self, incoming):
            endpoint = incoming.path.removeprefix(PROXY_PREFIX)
            if (not re.fullmatch(r"[A-Za-z0-9_./-]+", endpoint) or endpoint.startswith("/")
                    or ".." in endpoint.split("/") or self.headers.get("Sec-Fetch-Site") == "cross-site"):
                self.send_error(403)
                return
            host = "webapi.amap.com" if endpoint == "v4/map/styles" else "restapi.amap.com"
            query = [(k, v) for k, v in parse_qsl(incoming.query, keep_blank_values=True) if k != "jscode"]
            query.append(("jscode", secret))
            request = Request(f"https://{host}/{endpoint}?{urlencode(query)}",
                              headers={"User-Agent": self.headers.get("User-Agent", "hike-planner")})
            try:
                upstream = urlopen(request, timeout=12)
            except HTTPError as error:
                upstream = error
            except (URLError, OSError):
                self.send_error(502)
                return
            with upstream:
                body = upstream.read(8 * 1024 * 1024 + 1)
                if len(body) > 8 * 1024 * 1024:
                    self.send_error(502)
                    return
                self.reply(upstream.status, body.replace(secret.encode("ascii"), b""), upstream.headers.get_content_type())

    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        print("高德卫星图已配置。" if key else "当前可查看地形参考图。", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
