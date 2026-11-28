# S013: volatility-scaled momentum on M15 with 1:1.5 and 1:2 (v0.1, 2026-11-28)

Asked by the user. M15 only. Rules fixed before running, nothing tuned.

## Rule

- Bars: M15 built from M1, complete bars only. No entry when the signal or entry bar is in a no-trade hour.
- Momentum signal at the close of a bar: z = (close now minus close 8 bars ago) / (ATR x sqrt(8)),
  where ATR is the mean high-low range of the last 20 bars. The 8 bars must be contiguous (no gap).
- Enter when |z| is at least 1.0, in the direction of the move, at the next bar's open.
- Volatility scaling: the stop is 1 ATR from entry (so it widens when gold is wild and tightens when calm).
  Target is R x stop, with R = 1.5 and R = 2 (two versions).
- If stop and target both fall inside one bar, the stop is assumed first (conservative).
- Time cap: exit at the close of the 16th bar (4 hours). Exit early at the last bar before a gap or no-trade hour.
- One trade at a time. Cost $0.47 per round trip (spread 34 points plus slippage 5 in, 8 out).
- Data: research period only (2026-01-01 to 2026-06-30). Validation only if a version passes.

## Benchmark

Same entry bars, stop and target, but a random side (200 seeds). It shows what the stop and target alone give on a
random walk. The version must beat the 95th percentile of the random runs.

## Pass bar (fixed before running)

A version passes only if all hold:

1. At least 300 trades.
2. Average net pnl per trade above 0 after cost.
3. Day-level t above 2.4 (two versions are tried).
4. Both halves of the research period positive net.
5. Net above the 95th percentile of the random-side runs.

Gross pnl, win rate and the target-hit share are always reported. Per-session numbers are reported only,
they do not count toward the bar. Tries: 2. If none pass, rejected, final for this spec.
