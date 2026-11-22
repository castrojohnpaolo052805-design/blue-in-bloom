"""Serve the Blue in Bloom ASCII garden with Python's standard library."""

import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from flowers import render_frames


class GardenHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        directory = Path(__file__).resolve().parent / "dist"
        super().__init__(*args, directory=str(directory), **kwargs)

    def do_GET(self):
        if self.path != "/frames.json":
            return super().do_GET()

        payload = json.dumps(render_frames(), separators=(",", ":")).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="Local HTTP port")
    args = parser.parse_args()

    with ThreadingHTTPServer(("127.0.0.1", args.port), GardenHandler) as server:
        print(f"Blue in Bloom is at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
