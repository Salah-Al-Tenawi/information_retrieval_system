"""
Start all IR System services locally (no Docker required).

Each service runs as a subprocess. Gateway starts last, after all
backend services have had time to initialize.

Usage:
    python run_local.py                # start all services + frontend
    python run_local.py --no-frontend  # skip Streamlit
    python run_local.py --service preprocessing  # start one service only
"""

import argparse
import subprocess
import sys
import time
import signal
import os
from pathlib import Path

ROOT = Path(__file__).parent

SERVICES = [
    {"name": "Preprocessing",   "port": 8001, "dir": "services/preprocessing",   "args": ["main:app", "--port", "8001"]},
    {"name": "Indexing",        "port": 8002, "dir": "services/indexing",         "args": ["main:app", "--port", "8002"]},
    {"name": "Retrieval",       "port": 8003, "dir": "services/retrieval",        "args": ["main:app", "--port", "8003"]},
    {"name": "Ranking",         "port": 8004, "dir": "services/ranking",          "args": ["main:app", "--port", "8004"]},
    {"name": "QueryRefinement", "port": 8005, "dir": "services/query_refinement", "args": ["main:app", "--port", "8005"]},
    # Gateway last — depends on all other services
    {"name": "Gateway",         "port": 8000, "dir": "services/gateway",          "args": ["main:app", "--port", "8000"]},
]

FRONTEND = {"name": "Frontend", "port": 8501, "dir": "frontend"}


def _launch_uvicorn(svc: dict, reload: bool = True) -> subprocess.Popen:
    cwd = ROOT / svc["dir"]
    cmd = [sys.executable, "-m", "uvicorn", "--host", "0.0.0.0"] + svc["args"]
    if reload:
        cmd.append("--reload")
    env = {**os.environ, "PYTHONPATH": str(cwd)}
    return subprocess.Popen(cmd, cwd=cwd, env=env)


def _launch_streamlit() -> subprocess.Popen:
    cwd = ROOT / FRONTEND["dir"]
    cmd = [
        sys.executable, "-m", "streamlit", "run", "app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0",
        "--server.headless", "true",
    ]
    return subprocess.Popen(cmd, cwd=cwd)


def _shutdown(procs: list[subprocess.Popen], sig, frame) -> None:
    print("\nStopping all services...")
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
    print("All services stopped.")
    sys.exit(0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run IR System services locally")
    parser.add_argument("--no-frontend", action="store_true", help="Skip Streamlit frontend")
    parser.add_argument("--no-reload", action="store_true", help="Disable uvicorn --reload")
    parser.add_argument("--service", choices=[s["name"].lower() for s in SERVICES], help="Start a single service only")
    args = parser.parse_args()

    procs: list[subprocess.Popen] = []
    reload = not args.no_reload

    targets = SERVICES if not args.service else [s for s in SERVICES if s["name"].lower() == args.service]

    print("Starting IR System services...\n")
    for svc in targets:
        print(f"  ▸ {svc['name']:18s}  →  http://localhost:{svc['port']}")
        procs.append(_launch_uvicorn(svc, reload=reload))
        time.sleep(0.8)   # brief stagger so ports don't collide during startup

    if not args.no_frontend and not args.service:
        print(f"  ▸ {'Frontend':18s}  →  http://localhost:8501")
        procs.append(_launch_streamlit())

    print(f"""
┌─────────────────────────────────────────────┐
│  IR System running                          │
│                                             │
│  Frontend    →  http://localhost:8501       │
│  API Docs    →  http://localhost:8000/docs  │
│  Gateway     →  http://localhost:8000       │
│                                             │
│  Press Ctrl+C to stop all services          │
└─────────────────────────────────────────────┘
""")

    signal.signal(signal.SIGINT,  lambda s, f: _shutdown(procs, s, f))
    signal.signal(signal.SIGTERM, lambda s, f: _shutdown(procs, s, f))

    for p in procs:
        p.wait()


if __name__ == "__main__":
    main()
