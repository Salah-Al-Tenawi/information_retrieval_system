"""
Start all IR System services locally (no Docker required).

Each service runs as a subprocess. Gateway starts last, after all
backend services have had time to initialize.

Usage:
    python run_local.py                # start all services
    python run_local.py --no-frontend  # skip frontend
    python run_local.py --core-only    # start only the 5 core services + Gateway
    python run_local.py --service preprocessing  # start one service only
"""

import argparse
import subprocess
import sys
import time
import signal
import os
from pathlib import Path

# Print UTF-8 regardless of the console codepage (e.g. Arabic cp1256 can't
# encode the ▸/→ glyphs used below and would crash on launch).
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).parent

# Always launch the services with the project's venv interpreter (which has all
# the dependencies), even if run_local.py itself was started with a different
# Python (e.g. the system `python`). Falls back to the current interpreter.
_VENV_PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PYEXE = str(_VENV_PY) if _VENV_PY.exists() else sys.executable

# ── Core services (always started) ───────────────────────────────────────────
CORE_SERVICES = [
    {"name": "Preprocessing",   "port": 8001, "dir": "services/preprocessing",   "args": ["main:app", "--port", "8001"]},
    {"name": "Indexing",        "port": 8002, "dir": "services/indexing",         "args": ["main:app", "--port", "8002"]},
    {"name": "Retrieval",       "port": 8003, "dir": "services/retrieval",        "args": ["main:app", "--port", "8003"]},
    {"name": "Ranking",         "port": 8004, "dir": "services/ranking",          "args": ["main:app", "--port", "8004"]},
    {"name": "QueryRefinement", "port": 8005, "dir": "services/query_refinement", "args": ["main:app", "--port", "8005"]},
]

# ── Additional feature services (presentation set: RAG + Clustering + LTR) ─────
EXTRA_SERVICES = [
    {"name": "Clustering",      "port": 8006, "dir": "services/clustering",      "args": ["main:app", "--port", "8006"]},
    {"name": "LTR",             "port": 8010, "dir": "services/ltr",             "args": ["main:app", "--port", "8010"]},
    {"name": "RAG",             "port": 8013, "dir": "services/rag",             "args": ["main:app", "--port", "8013"]},
    # Gateway last — depends on all other services
    {"name": "Gateway",         "port": 8000, "dir": "services/gateway",         "args": ["main:app", "--port", "8000"]},
]

ALL_SERVICES = CORE_SERVICES + EXTRA_SERVICES
ALL_NAMES    = [s["name"].lower() for s in ALL_SERVICES]

FRONTEND = {"name": "Frontend", "port": 5173, "dir": "frontend"}


def _launch_uvicorn(svc: dict, reload: bool = True, offline: bool = True) -> subprocess.Popen:
    cwd = ROOT / svc["dir"]
    cmd = [PYEXE, "-m", "uvicorn", "--host", "0.0.0.0"] + svc["args"]
    if reload:
        cmd.append("--reload")
    env = {**os.environ, "PYTHONPATH": str(cwd)}
    if offline:
        # Run models/tokenizers strictly from the local HF + NLTK caches (no
        # network) — the project must work offline. Prefetch once while online
        # with: python data/prefetch_models.py
        env.setdefault("HF_HUB_OFFLINE", "1")
        env.setdefault("TRANSFORMERS_OFFLINE", "1")
    if svc["name"] == "Retrieval":
        # Pre-load the indexes at startup (background thread) so the UI finds
        # ready datasets without a manual /load. Override with the env var,
        # e.g. set AUTO_LOAD_DATASETS=quora  (single dataset = faster/lighter).
        env.setdefault("AUTO_LOAD_DATASETS", "quora,touche")
    return subprocess.Popen(cmd, cwd=cwd, env=env)


def _launch_frontend() -> subprocess.Popen:
    """Try npm dev server; fall back to Streamlit if package.json missing."""
    cwd = ROOT / FRONTEND["dir"]
    if (cwd / "package.json").exists():
        return subprocess.Popen(["npm", "run", "dev"], cwd=cwd, shell=True)
    return subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py",
         "--server.port", "8501", "--server.address", "0.0.0.0",
         "--server.headless", "true"],
        cwd=cwd,
    )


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
    parser.add_argument("--no-frontend", action="store_true", help="Skip frontend")
    parser.add_argument("--no-reload",   action="store_true", help="Disable uvicorn --reload")
    parser.add_argument("--core-only",   action="store_true", help="Start only the 5 core services + Gateway")
    parser.add_argument("--service", choices=ALL_NAMES, help="Start a single service only")
    parser.add_argument("--online",      action="store_true",
                        help="Allow model downloads (default: offline from local cache)")
    args = parser.parse_args()

    reload  = not args.no_reload
    offline = not args.online

    if args.service:
        targets = [s for s in ALL_SERVICES if s["name"].lower() == args.service]
    elif args.core_only:
        targets = CORE_SERVICES + [s for s in EXTRA_SERVICES if s["name"] == "Gateway"]
    else:
        targets = ALL_SERVICES

    procs: list[subprocess.Popen] = []

    print("Starting IR System services...\n")
    for svc in targets:
        print(f"  ▸ {svc['name']:18s}  →  http://localhost:{svc['port']}")
        procs.append(_launch_uvicorn(svc, reload=reload, offline=offline))
        time.sleep(0.6)

    if not args.no_frontend and not args.service:
        print(f"  ▸ {'Frontend':18s}  →  http://localhost:{FRONTEND['port']}")
        procs.append(_launch_frontend())

    print(f"""
┌─────────────────────────────────────────────────┐
│  IR System 2026 running                         │
│                                                 │
│  Frontend    →  http://localhost:5173           │
│  API Docs    →  http://localhost:8000/docs      │
│  Gateway     →  http://localhost:8000           │
│                                                 │
│  Core services : 8001 – 8005                    │
│  Features      : Clustering 8006 · LTR 8010     │
│                  RAG 8013                        │
│                                                 │
│  Press Ctrl+C to stop all services              │
└─────────────────────────────────────────────────┘
""")

    signal.signal(signal.SIGINT,  lambda s, f: _shutdown(procs, s, f))
    signal.signal(signal.SIGTERM, lambda s, f: _shutdown(procs, s, f))

    for p in procs:
        p.wait()


if __name__ == "__main__":
    main()
