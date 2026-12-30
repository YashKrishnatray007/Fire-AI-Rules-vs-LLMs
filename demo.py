"""Loopback-only interview demo. No model calls or remote assets."""

import csv
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from project_a.service import answer
from project_b.audit import audit, sample
from project_b.bench import KINDS, data, detect, inject

_, _, model, batches = data()


def integer(value):
    if (
        type(value) == int
        or isinstance(value, str)
        and value.isascii()
        and value.isdigit()
    ):
        return int(value)
    raise ValueError("Expected a whole number.")


def process(body):
    if "csv" in body:
        return audit(body["csv"], model)
    if "text" in body:
        if body["engine"] not in ("hand", "compiled"):
            raise ValueError("Select a local engine")
        return answer(body["text"], integer(body["year"]), body["engine"])
    kind = body["kind"]
    rate = integer(body["rate"]) / 100
    if kind not in KINDS or not 0.01 <= rate <= 0.5:
        raise ValueError("Invalid fault parameters")
    index = integer(body.get("batch", 1))
    if not 1 <= index <= len(batches):
        raise ValueError("Batch must be 1–25.")
    original = batches[index - 1]
    changed, labels = inject(original, kind, rate, 41 + index)
    result = []
    for f in ("rule", "stat", "hybrid"):
        flags = detect(changed, model, f)[kind]
        result.append(
            dict(
                method=f,
                hits=len(flags.keys() & labels),
                total=len(labels),
                false=len(detect(original, model, f)[kind]),
                example=next(iter(flags.values()), "No alert"),
                extra=len(flags.keys() - labels),
                details=[
                    dict(
                        row=i + 1,
                        changed=i in labels,
                        reason=flags.get(i, "Missed"),
                        fields=sorted(
                            k
                            for k in original[i].keys() | changed[i].keys()
                            if original[i].get(k) != changed[i].get(k)
                        ),
                    )
                    for i in sorted(labels | flags.keys())
                ],
            )
        )
    return result


class Handler(BaseHTTPRequestHandler):
    def send(self, content, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.path == "/sample.csv":
            rows, _ = inject(batches[0], "chronology", 0.05)
            return self.send(sample(rows).encode(), "text/csv")
        if self.path == "/health":
            return self.send(b'{"status":"ok"}', "application/json")
        if self.path not in ("/", "/demo.html"):
            return self.send(b"Not found", "text/plain", 404)
        self.send(Path(__file__).with_name("demo.html").read_bytes(), "text/html")

    def do_POST(self):
        try:
            if self.path != "/run":
                return self.send(b"Not found", "text/plain", 404)
            size = int(self.headers.get("Content-Length", 0))
            if (
                not 0 < size <= 4000000
                or self.headers.get_content_type() != "application/json"
            ):
                raise ValueError("Expected JSON up to 4 MB")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected an object")
            result = process(payload)
            self.send(json.dumps(result, default=str).encode(), "application/json")
        except (
            csv.Error,
            RecursionError,
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            ArithmeticError,
        ) as exc:
            self.send(
                json.dumps({"question": str(exc)}).encode(), "application/json", 400
            )


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}"
    print(url, "   Ctrl+C to stop")
    if "--quiet" not in sys.argv:
        webbrowser.open(url)
    server.serve_forever()
