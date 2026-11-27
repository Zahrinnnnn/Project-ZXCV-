"""Does trendiness persist at M5, M15 and H1? Research and validation periods only.

The sizes, window and pass bar are fixed in research/horizons.py before this was run."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.horizons import (  # noqa: E402
    BAR_MINUTES, T_BAR, WINDOW_BARS, efficiency, passes, persistence, resample_bars)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = {p: load_bars(store, meta["id"], cfg, (p,)) for p in ("research", "validation")}
    print(f"dataset {meta['id']}. Pass bar: rank correlation > 0 and t > {T_BAR}, in both periods")
    results = {}
    for minutes in BAR_MINUTES:
        verdicts = []
        for period, bars in m1.items():
            n = WINDOW_BARS[minutes]
            result = persistence(efficiency(resample_bars(bars, minutes), minutes, n), n)
            results[f"M{minutes}_{period}"] = result
            verdicts.append(passes(result))
            print(f"M{minutes:<3} {period:<10} samples {result['samples']:>5}  "
                  f"rank corr {result['rank_corr']:+.3f}  t {result['t']:+.2f}")
        print(f"M{minutes:<3} -> {'PASS' if all(verdicts) else 'fail'}")
    path = record("horizon_persistence", frames=m1, results=results,
                  params={"dataset_id": meta["id"], "window_bars": WINDOW_BARS, "t_bar": T_BAR})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
