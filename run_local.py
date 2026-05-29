"""
Start all IR System services locally (no Docker required).

Each service runs in a subprocess on its designated port.
Press Ctrl+C to stop all services.

Usage:
    python run_local.py              # start all 7 services
    python run_local.py --no-frontend  # skip Streamlit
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
    {"name": "Preprocessing",    "port": 8001, "dir": "services/preprocessing",    "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]},
    {"name": "Indexing",         "port": 8002, "dir": "services/indexing",          "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002", "--reload"]},
    {"name": "Retrieval",        "port": 8003, "dir": "services/retrieval",         "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003", "--reload"]},
    {"name": "Ranking",          "port": 8004, "dir": "services/ranking",           "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8004", "--reload"]},
    {"name": "QueryRefinement",  "port": 8005, "dir": "services/query_refinement",  "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005", "--reload"]},
    {"name": "Gateway",          "port": 8000, "dir": "services/gateway",           "cmd": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]},
]

FRONTEND = {"name": "Frontend", "port": 8501, "dir": "frontend", "cmd": ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]}


def start_service(svc: dict) -> subprocess.Popen:
    cwd = ROOT / svc["dir"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cwd)
    proc = subprocess.Popen(
        [sys.executable, "-m"] + svc["cmd"] if svc["cmd"][0] != "streamlit" else svc["cmd"],
        cwd=cwd,
        env=env,
    )
    return proc


def start_uvicorn(svc: dict) -> subprocess.Popen:
    cwd = ROOT / svc["dir"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cwd)
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn"] + svc["cmd"][1:],
        cwd=cwd,
        env=env,
    )
    return proc


def start_streamlit(svc: dict) -> subprocess.Popen:
    cwd = ROOT / svc["dir"]
    return subprocess.Popen(svc["cmd"], cwd=cwd)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-frontend", action="store_true", help="Skip Streamlit frontend")
    args = parser.parse_args()

    procs: list[subprocess.Popen] = []

    print("Starting IR System services...\n")

    for svc in SERVICES:
        print(f"  Starting {svc['name']} on :{svc['port']}...")
        proc = start_uvicorn(svc)
        procs.append(proc)
        time.sleep(0.5)

    if not args.no_frontend:
        print(f"  Starting Frontend on :8501...")
        procs.append(start_streamlit(FRONTEND))

    print(f"""
All services started:
  Gateway       →  http://localhost:8000
  Preprocessing →  http://localhost:8001
  Indexing      →  http://localhost:8002
  Retrieval     →  http://localhost:8003
  Ranking       →  http://localhost:8004
  QueryRefine   →  http://localhost:8005
  Frontend      →  http://localhost:8501
  API Docs      →  http://localhost:8000/docs

Press Ctrl+C to stop all services.
""")

    def shutdown(sig, frame):
        print("\nStopping all services...")
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait()
        print("All stopped.")
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    for p in procs:
        p.wait()


if __name__ == "__main__":
    main()
