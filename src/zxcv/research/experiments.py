"""Experiment records, so a result can be traced and reproduced.

Each run writes one JSON file: the code commit, a fingerprint of the exact data frames used,
the periods, the parameters and the results. `verify` later says whether the data still
matches. A record is evidence of what was run, not proof the result is real.
"""

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from zxcv.core.config import ROOT

RESULTS_DIR = ROOT / "results"


def fingerprint(frame: pd.DataFrame) -> dict:
    """Hash of the index and every value. Any changed, added or removed row changes it."""
    digest = hashlib.sha256(pd.util.hash_pandas_object(frame, index=True).to_numpy().tobytes())
    digest.update(",".join(map(str, frame.columns)).encode())
    first = frame.index[0].isoformat() if len(frame) else None
    last = frame.index[-1].isoformat() if len(frame) else None
    return {"sha256": digest.hexdigest(), "rows": len(frame), "first": first, "last": last}


def code_version(root: Path = ROOT) -> dict:
    """Git commit and whether files had uncommitted changes. 'unknown' if git is unavailable."""
    def git(*args: str) -> str | None:
        try:
            out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return out.stdout.strip() if out.returncode == 0 else None

    commit, status = git("rev-parse", "HEAD"), git("status", "--porcelain")
    return {"commit": commit or "unknown", "uncommitted_changes": None if status is None else bool(status)}


def record(name: str, *, frames: dict[str, pd.DataFrame], params: dict, results: dict,
           notes: str = "", folder: Path = RESULTS_DIR, now_utc: datetime | None = None) -> Path:
    """Write the record and return its path. `frames` maps a label such as 'validation' to the data used."""
    now = now_utc or datetime.now(timezone.utc)
    entry = {
        "name": name,
        "run_at_utc": now.isoformat(timespec="seconds"),
        "code": code_version(),
        "environment": {"python": platform.python_version(), "pandas": pd.__version__,
                        "numpy": np.__version__},
        "data": {label: fingerprint(frame) for label, frame in frames.items()},
        "params": params,
        "results": results,
        "notes": notes,
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y-%m-%d}_{name}.json"
    path.write_text(json.dumps(entry, indent=2, default=str) + "\n", encoding="utf-8")
    return path


def verify(path: Path, frames: dict[str, pd.DataFrame]) -> list[str]:
    """Problems found comparing a record with the data now. An empty list means the data matches."""
    entry = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    for label, saved in entry["data"].items():
        if label not in frames:
            problems.append(f"{label}: data not supplied")
        elif fingerprint(frames[label])["sha256"] != saved["sha256"]:
            problems.append(f"{label}: data has changed since the run")
    return problems
