import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from zxcv.research.experiments import code_version, fingerprint, record, verify


def frame(n=50, seed=0):
    rng = np.random.default_rng(seed)
    index = pd.date_range("2025-03-03", periods=n, freq="1min", tz="UTC")
    return pd.DataFrame({"close": 2000 + rng.normal(0, 1, n).cumsum(), "spread": 18}, index=index)


def test_fingerprint_is_stable_and_catches_any_change():
    a = frame()
    assert fingerprint(a) == fingerprint(a.copy())
    changed = a.copy()
    changed.iloc[10, 0] += 0.01
    assert fingerprint(changed)["sha256"] != fingerprint(a)["sha256"]
    assert fingerprint(a.iloc[:-1])["sha256"] != fingerprint(a)["sha256"]
    assert fingerprint(a.rename(columns={"spread": "sprd"}))["sha256"] != fingerprint(a)["sha256"]
    assert fingerprint(a)["rows"] == 50


def test_record_writes_a_traceable_file_and_verify_detects_changed_data(tmp_path):
    data = {"validation": frame()}
    path = record("demo", frames=data, params={"window": 20}, results={"t": 1.5}, notes="x",
                  folder=tmp_path, now_utc=datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc))
    assert path.name == "2026-11-27_demo.json"
    entry = json.loads(path.read_text(encoding="utf-8"))
    assert entry["params"] == {"window": 20} and entry["results"] == {"t": 1.5}
    assert entry["data"]["validation"]["rows"] == 50 and "commit" in entry["code"]
    assert verify(path, data) == []
    altered = {"validation": data["validation"].iloc[:-1]}
    assert verify(path, altered) == ["validation: data has changed since the run"]
    assert verify(path, {}) == ["validation: data not supplied"]


def test_code_version_does_not_crash_outside_a_git_folder(tmp_path):
    assert code_version(tmp_path)["commit"] == "unknown"
