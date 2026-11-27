"""S008 on the RESEARCH period (2018-04-02 to 2022-12-31). Validation (2023 to 2025) and the 2026 second look run only for a
lookback that passes research, as the spec says (docs/strategies/S008_daily_momentum.md section 7)."""

import sys
from datetime import date
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_daily  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.momentum_daily import LOOKBACKS, direction, net_returns, placebo_p, size, stats  # noqa: E402

START, WARM_END = date(2017, 10, 11), date(2018, 4, 1)
RESEARCH = (date(2018, 4, 2), date(2022, 12, 31))
VALIDATION = (date(2023, 1, 1), date(2025, 12, 31))
SECOND_LOOK = (date(2026, 1, 1), date(2026, 11, 26))
T_BAR, P_RESEARCH, P_VALIDATION, DD_LIMIT = 2.1, 0.017, 0.10, 0.25
SWAP = 0.03          # sensitivity only: 3% a year on the size held, long or short


def window(index: pd.DatetimeIndex, span: tuple[date, date]):
    local = pd.Series(index.tz_convert("Europe/Athens").date, index=index)
    keep = (local >= span[0]) & (local <= span[1])
    return keep.to_numpy()


def evaluate(close: pd.Series, n: int, span: tuple[date, date], placebo_threshold: float) -> dict:
    d, s = direction(close, n), size(close)
    pos = d * s
    keep = window(close.index, span)
    r = net_returns(close, pos)[keep]
    long_r = net_returns(close, s)[keep]
    res = stats(r, pos[keep])
    res["always_long_sharpe"] = stats(long_r)["sharpe"]
    res["swap_sensitivity_monthly_mean"] = stats(net_returns(close, pos, swap_per_year=SWAP)[keep])["monthly_mean"]
    sub_close = close[keep]
    res["placebo_p"] = placebo_p(sub_close, d[keep], s[keep], slice(None), res["sharpe"])
    res["checks"] = {"net_above_zero": res["monthly_mean"] > 0, "beats_always_long": res["sharpe"] > res["always_long_sharpe"],
                     "placebo": res["placebo_p"] < placebo_threshold, "drawdown": res["max_drawdown"] <= DD_LIMIT}
    return res


def show(label: str, n: int, res: dict) -> None:
    print(f"{label} N={n:>3}: months {res['months']}, monthly mean {100 * res['monthly_mean']:+.2f}% (t {res['monthly_t']:+.2f}), Sharpe {res['sharpe']:+.2f} "
          f"(always-long {res['always_long_sharpe']:+.2f}), total {100 * res['total_return']:+.0f}%, max drawdown {100 * res['max_drawdown']:.0f}%, "
          f"placebo p {res['placebo_p']:.3f}, sign changes {res.get('sign_changes')}, in market {100 * res.get('days_in_market', 0):.0f}%, "
          f"monthly mean with 3% swap {100 * res['swap_sensitivity_monthly_mean']:+.2f}%")


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "D1"][-1]
        bars = load_daily(store, meta["id"], START, SECOND_LOOK[1])
    close = bars["close"]
    print(f"dataset {meta['id']}, daily bars {len(close)} from {close.index[0]:%Y-%m-%d} to {close.index[-1]:%Y-%m-%d}")
    print(f"bar (research): net monthly mean > 0, monthly t > {T_BAR}, Sharpe above always-long, placebo p < {P_RESEARCH}, drawdown <= {DD_LIMIT:.0%}; "
          f"a lookback also needs a neighbouring lookback with a positive net monthly mean")
    results, research = {}, {}
    for n in LOOKBACKS:
        res = evaluate(close, n, RESEARCH, P_RESEARCH)
        res["checks"]["t_bar"] = res["monthly_t"] > T_BAR
        research[n] = res
        show("research", n, res)
        print(f"   checks: {res['checks']}")
    passed = []
    for i, n in enumerate(LOOKBACKS):
        neighbours = [research[LOOKBACKS[j]]["monthly_mean"] for j in (i - 1, i + 1) if 0 <= j < len(LOOKBACKS)]
        if all(research[n]["checks"].values()) and any(m > 0 for m in neighbours):
            passed.append(n)
    results["research"] = {str(n): r for n, r in research.items()}
    print()
    if not passed:
        print("NOT PASSED: S008 is rejected at step 0 (research). Validation and 2026 were not run.")
    else:
        print(f"Research passed for N = {passed}. Running validation once, then the second look.")
        for n in passed:
            val = evaluate(close, n, VALIDATION, P_VALIDATION)
            show("validation", n, val)
            ok = all(val["checks"].values())
            print(f"   checks: {val['checks']} -> {'PASS' if ok else 'FAIL'}")
            second = evaluate(close, n, SECOND_LOOK, 1.0)
            show("2026 look ", n, second)
            results[f"validation_{n}"] = {**val, "passed": ok}
            results[f"second_look_{n}"] = second
    path = record("s008_daily_momentum", frames={"daily": bars}, params={"dataset_id": meta["id"], "lookbacks": LOOKBACKS, "t_bar": T_BAR,
                  "placebo_research": P_RESEARCH, "placebo_validation": P_VALIDATION, "drawdown_limit": DD_LIMIT},
                  results={"passed_research": passed, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
