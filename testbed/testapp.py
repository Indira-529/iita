"""TestApp - a tiny, safe application that we deliberately break.

Safety rules built in:
  * listens on 127.0.0.1 only (not reachable from other computers)
  * at most MAX_WORKERS load processes, each busy only DUTY of the time
  * every load stops by itself after MAX_LOAD_SECONDS, whatever happens
"""
import json
import multiprocessing as mp
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST, PORT = "127.0.0.1", 9100
BASE = Path(__file__).parent
STATE_DIR = BASE / "state"
LOG_DIR = BASE / "logs"
STATE_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
RELAPSE_FILE = STATE_DIR / "relapse_armed.json"   # "bad config that survives a restart"
SIDECAR_FLAG = STATE_DIR / "sidecar_active"       # written by sidecar_load.py

MAX_WORKERS = 2            # safety cap: never more than 2 load processes
DUTY = 0.6                 # each worker is busy 60% of the time (about 0.6 of one core)
MAX_LOAD_SECONDS = 180     # safety cap: every load stops by itself
SLOW_SYMPTOM_S = 0.3       # extra delay while a fault is active (simulated slow app)
START_TIME = time.time()


def log(message):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}"
    with open(LOG_DIR / "testapp.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def _burn(duty, seconds):
    """Keep one CPU core busy for `duty` of every 100 ms, for `seconds`."""
    end = time.time() + seconds
    while time.time() < end:
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 0.1 * duty:
            pass
        time.sleep(0.1 * (1 - duty))


class LoadManager:
    """Starts and stops the CPU load worker processes."""

    def __init__(self):
        self.procs = []
        self.lock = threading.RLock()

    def start(self, workers, seconds):
        workers = min(workers, MAX_WORKERS)
        seconds = min(seconds, MAX_LOAD_SECONDS)
        with self.lock:
            self.stop()
            for _ in range(workers):
                p = mp.Process(target=_burn, args=(DUTY, seconds), daemon=True)
                p.start()
                self.procs.append(p)
        log(f"load started: workers={workers} seconds={seconds}")

    def stop(self):
        with self.lock:
            for p in self.procs:
                if p.is_alive():
                    p.terminate()
            self.procs = []

    def active(self):
        with self.lock:
            return any(p.is_alive() for p in self.procs)


loads = LoadManager()


def under_pressure():
    """True while the app is 'sick': own load running, or the external sidecar running."""
    if loads.active():
        return True
    try:
        return time.time() - SIDECAR_FLAG.stat().st_mtime < MAX_LOAD_SECONDS
    except FileNotFoundError:
        return False


def small_job():
    """A fixed ~20 ms piece of work that stands in for a real request."""
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 0.02:
        pass


def start_fault(kind, seed):
    rng = random.Random(seed)            # same seed -> same behaviour every time
    if kind == "persistent":             # stays until the app is restarted
        loads.start(MAX_WORKERS, MAX_LOAD_SECONDS)
    elif kind == "transient":            # ends by itself after 20-40 s
        loads.start(MAX_WORKERS, rng.randint(20, 40))
    elif kind == "relapse":              # restart helps, then it comes back
        loads.start(MAX_WORKERS, MAX_LOAD_SECONDS)
        RELAPSE_FILE.write_text(json.dumps({"delay": rng.randint(25, 45)}))
    log(f"fault injected: kind={kind} seed={seed}")


def schedule_relapse_if_armed():
    """After a (re)start, bring the load back later if a relapse was armed."""
    if RELAPSE_FILE.exists():
        delay = json.loads(RELAPSE_FILE.read_text())["delay"]
        RELAPSE_FILE.unlink()
        timer = threading.Timer(delay, lambda: loads.start(MAX_WORKERS, MAX_LOAD_SECONDS))
        timer.daemon = True
        timer.start()
        log(f"relapse scheduled in {delay}s")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):        # keep the console quiet
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "uptime_s": round(time.time() - START_TIME, 1)})
        elif self.path == "/work":
            small_job()
            if under_pressure():
                time.sleep(SLOW_SYMPTOM_S)
            self._send(200, {"done": True})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/fault" and data.get("kind") in ("persistent", "transient", "relapse"):
            start_fault(data["kind"], int(data.get("seed", 1)))
            self._send(200, {"injected": data["kind"]})
        elif self.path == "/clear":
            loads.stop()
            self._send(200, {"cleared": True})
        else:
            self._send(400, {"error": "bad request"})


if __name__ == "__main__":
    log("TestApp starting")
    schedule_relapse_if_armed()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        loads.stop()
        log("TestApp stopped")
