"""Gzip-compressed pickle I/O with backward-compatible loading.

Persisted index/model files are gzip-compressed to save disk space (a project
requirement — models and indexes are stored compressed, never trained at query
time). ``load_pickle`` auto-detects the gzip magic header, so any older
uncompressed pickle files still load unchanged.
"""
import gzip
import pickle
from pathlib import Path

_GZIP_MAGIC = b"\x1f\x8b"


def save_pickle(obj, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wb", compresslevel=6) as f:
        pickle.dump(obj, f, protocol=pickle.HIGHEST_PROTOCOL)


def load_pickle(path):
    path = Path(path)
    with open(path, "rb") as f:
        magic = f.read(2)
    opener = gzip.open if magic == _GZIP_MAGIC else open
    with opener(path, "rb") as f:
        return pickle.load(f)
