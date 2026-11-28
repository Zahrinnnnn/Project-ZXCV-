# S014: intraday momentum, volatility-scaled, 4-hour hold (v0.1, 2026-11-28)

Asked by the user: make daily momentum (S008) intraday with a maximum hold of 4 hours. Rules fixed before running.

## How it differs from S003, S012 and S013

Those used M1 data of 2026 only, so 2026 was the only year tested. This one uses H1 bars (stored from 2017) and
the S008 periods, so it sees about 4.7 years of research and 3 years of validation. No stop and no target:
a plain fixed hold, so the signal is tested alone.

## Rule

- Bars: stored H1 bars, UTC, no-trade hours (daily break, Friday close, Sunday open) not traded.
- Signal at the close of a bar: sign of (close now minus close L bars ago). L is 4, 12 or 24 bars (hours of trading).
  Up means long, down means short. Always in the market, no threshold. All three L are run, none tuned.
- Entry at the next bar's open. Exit at the close of the 4th bar (4-hour hold). Exit earlier at the last bar before a gap or no-trade hour.
- Then the next signal is read at that close. One trade at a time.
- Size (volatility scaling): the trade is measured in units of its expected move, which is the exponentially weighted
  standard deviation of 1-hour returns (alpha 0.06, known at the signal close) times the square root of the bars held.
  A quiet market is therefore not given less credit than a wild one.
- Cost: 1.2 basis points of price per round trip (the $0.47 now at about $4,000 gold), taken as a share of price so old years are not overcharged.
- Periods, as S008: research 2018-04-02 to 2022-12-31 (step 0), validation 2023-01-01 to 2025-12-31 (run once, only for a passer),
  2026-01-01 to 2026-11-26 second look (reported only, not unseen).

## Benchmarks

- Always long, same entries, same sizing and cost. This is gold's drift, mostly the 2019 to 2025 bull run.
- Random side, same entries, 200 seeds. 95th percentile of net per trade is the placebo bar.

## Pass bar (fixed before running)

Step 0 on research, per lookback:

1. At least 1,000 trades.
2. Net mean per trade above 0.
3. Day-level t above 2.4 (three lookbacks tried).
4. Both halves of the research period positive net.
5. Net above the always-long net and above the random-side 95th percentile.

Step 1, validation, once, only for a lookback that passed step 0: net above 0, above always-long, both halves positive.
Always reported: gross and net in basis points, and the same split by year. Tries: 3. If none pass, rejected, final for this spec.
