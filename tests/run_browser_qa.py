from __future__ import annotations

import argparse
import functools
import os
from pathlib import Path
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", choices=("smoke", "guards"), default="smoke")
    parser.add_argument("--failure-probe", choices=("none", "overlap"), default="none")
    args = parser.parse_args()
    node = os.environ.get("NODE_BINARY") or shutil.which("node")
    if not node or not (ROOT / "outputs/index.html").is_file():
        parser.error("Node.js and a built outputs/index.html are required")
    handler = functools.partial(QuietHandler, directory=str(ROOT / "outputs"))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        env = {**os.environ, "DASHBOARD_URL": f"http://127.0.0.1:{server.server_port}/",
               "QA_FAILURE_PROBE": args.failure_probe}
        script = "dashboard_browser_smoke.cjs" if args.suite == "smoke" else "dashboard_browser_gate.test.cjs"
        command = [node, *([] if args.suite == "smoke" else ["--test"]), str(ROOT / "tests" / script)]
        try:
            return subprocess.run(command, cwd=ROOT, env=env, timeout=600, check=False).returncode
        except subprocess.TimeoutExpired:
            print("Browser QA exceeded its 10-minute limit", flush=True)
            return 1
        finally:
            server.shutdown()
            thread.join(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
