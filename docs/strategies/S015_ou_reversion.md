# S015: Ornstein-Uhlenbeck mean reversion, signal on M15, entry on M5 (v0.1, 2026-11-28)

Asked by the user. Rules fixed before running, nothing tuned.

## Idea

If gold's price behaves like an OU process (pulled back toward a moving centre at some speed), a price far from its
centre should drift back. M15 decides when the price is stretched and the pull-back is fast. M5 times the entry.

## Rule

- Bars: M15 and M5 built from M1, complete bars only. No-trade hours are not traded.
- OU fit at the close of each M15 bar, on the last 64 M15 closes (log price x): regress the change x(t) - x(t-1) on
  x(t-1). Slope b must be between -1 and 0. Pull-back speed = -ln(1+b) per bar, half-life = ln2 / that, in bars.
  Centre mu = -a / b. Spread of price around the centre = residual sd / sqrt(1 - (1+b)^2). z = (x now - mu) / that spread.
  The 64 bars may span at most one daily break (no weekend).
- Signal: |z| at least 2.0 and half-life between 2 and 16 M15 bars (30 minutes to 4 hours). Fade it:
  z above 0 means short, z below 0 means long.
- Entry on M5: in the next three M5 bars after the M15 close, wait for the first M5 bar that closes back toward the
  centre (down for a short, up for a long). Enter at the next M5 bar's open. If none comes, the signal is dropped.
- Exit, two versions (both tried):
  - A: close the trade 1 hour after entry (12 M5 bars).
  - B: stop at 1 times the M15 ATR (mean range of the last 20 M15 bars) from entry, target at 1.5 times that,
    1-hour cap. If stop and target fall in one bar, the stop is assumed first.
  Both exit early at the last bar before a gap or no-trade hour. One trade at a time.
- Cost $0.47 per round trip.
- Data: research period only (2026-01-01 to 2026-06-30). Validation only if a version passes.

## Benchmark

Same entry times, random side, 200 seeds. A version must beat the 95th percentile of the random runs.

## Pass bar (fixed before running)

A version passes only if all hold:

1. At least 300 trades.
2. Average net pnl per trade above 0 after cost.
3. Day-level t above 2.4 (two versions tried).
4. Both halves of the research period positive net.
5. Net above the random-side 95th percentile.

Always reported: gross pnl, win rate, exit mix. If the OU filter gives fewer than 300 trades the verdict is
"not enough trades", not a pass or a fail of the idea. Tries: 2. If none pass, rejected, final for this spec.

## v0.2 (2026-11-28, written before the run)

v0.1 gave 65 and 86 trades, under the 300-trade floor, so it gave no verdict. The user asked to loosen the stretch.

- Change: the stretch threshold goes from 2.0 to 1.5. Nothing else changes (window 64, half-life 2 to 16 bars, M5 confirm,
  versions A and B, cost $0.47, research period only, random-side benchmark).
- Pass bar as v0.1 with one change: day-level t above 2.5, because the same idea is now tried in four forms
  (two exits, two thresholds).
- This is the last loosening. If v0.2 is still under 300 trades it is "not enough data" and the idea stops here.
  Versions tried: 2.
