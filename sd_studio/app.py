"""短剧产线控制台 · 本机 HTTP 服务骨架（仅标准库）.

启动：python app.py
访问：http://127.0.0.1:8765
路由处理见 core/httproutes.py（RouteMixin）。
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import config, db, media, supervisor, worker  # noqa: E402
from core.httproutes import RouteMixin, sha256_of  # noqa: E402,F401  (兼容旧导入)


class Handler(RouteMixin, BaseHTTPRequestHandler):
    server_version = "SDStudio/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[sd-studio] " + (fmt % args) + "\n")

    def _send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, obj)

    def _err(self, code, msg):
        self._json(code, {"ok": False, "error": str(msg)})

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception as e:
            raise ValueError("JSON 解析失败: " + str(e)) from e

    def _dispatch(self, method):
        u = urlparse(self.path)
        path = unquote(u.path)
        query = parse_qs(u.query)
        q = {k: v[0] for k, v in query.items()}
        try:
            if method == "GET":
                return self._get(path, q)
            if method == "POST":
                # 素材图上传走原始字节流，不能先按 JSON 解析
                if path.startswith("/api/assets/") and path.endswith("/image"):
                    return self._post_asset_image(path, q)
                return self._post(path, q, self._body())
            if method == "PUT":
                return self._put(path, q, self._body())
            if method == "DELETE":
                return self._delete(path, q)
        except ValueError as e:
            return self._err(400, e)
        except worker.GateError as e:
            return self._err(409, e)
        except Exception as e:
            traceback.print_exc()
            db.audit("http_error", detail=str(e)[:1000])
            return self._err(500, e)
        return self._err(404, "未找到路由")

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def do_HEAD(self):
        # 浏览器取视频时可能先探 HEAD，这里只回头部
        u = urlparse(self.path)
        path, q = unquote(u.path), {k: v[0] for k, v in parse_qs(u.query).items()}
        if path == "/api/file":
            full = media.resolve(q.get("p", ""))
            if not full:
                self.send_response(404)
                self.end_headers()
                return
            size = os.path.getsize(full)
            self.send_response(200)
            self.send_header("Content-Type", media.mime_of(full))
            self.send_header("Content-Length", str(size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            return
        self._err(405, "不支持 HEAD")


def main():
    db.init()
    worker.start()
    supervisor.start()
    server = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    print(f"[sd-studio] http://{config.HOST}:{config.PORT}")
    print(f"[sd-studio] ComfyUI: {config.COMFY_URL}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        supervisor.stop()
        worker.stop()
        server.shutdown()


if __name__ == "__main__":
    main()
