"""Spread against movement by session and news-day stand-ins. Research and validation periods only."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.session_cost import BIG_DAY_QUANTILE, breakdown  # noqa: E402


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = {p: load_bars(store, meta["id"], cfg, (p,)) for p in ("research", "validation")}
    pd.set_option("display.width", 200)
    results = {}
    for period, bars in m1.items():
        tables = breakdown(bars, meta["point"])
        results[period] = {name: t.round(2).reset_index().to_dict("records") for name, t in tables.items()}
        for name, t in tables.items():
            print(f"\n{period}: {name}\n{t.round(2).to_string()}")
    path = record("session_cost", frames=m1, results=results,
                  params={"dataset_id": meta["id"], "big_day_quantile": BIG_DAY_QUANTILE},
                  notes="Big days are picked after the fact. No news calendar. Spread is the bar field, so short spikes may be hidden.")
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
