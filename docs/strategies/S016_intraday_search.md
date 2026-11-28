# S016: search for an intraday edge, 1-hour hold or 1:1.5, 2025 search and 2026 test (v0.1, 2026-11-28)

Asked by the user: "find a strategy that works on intraday scalping, holding 1 hour or 1:1.5, using 2025 and 2026 data only".
This is a search, so the guard against luck is the split. 2025 is used to search. 2026 is used once, to test the few
candidates the search picks. Rules and bars fixed before running, nothing tuned after.

## Data

- HFM `XAUUSDc` M1 bars, dataset 4 (collected 2026-11-28, 2025-01-02 to 2026-11-27).
- Search: 2025-01-01 to 2025-12-31. Test: 2026-01-01 to 2026-11-27.
- 2026 is not fully clean. Earlier studies looked at it (S012, S013, S015, the session studies), but none of them
  tested these signals. The session study found no direction lean by session in 2026.

## Common rules

- Entry at the open of an M1 bar. Every signal uses only bars that closed before the entry. A signal bar must not be
  a no-trade bar, and the entry bar must come within 5 minutes of it. For an F4 sweep, the poke bar itself can be the
  bar that closes back inside.
- Skip an entry if the next 60 minutes hold a no-trade bar (daily break, Friday close, Sunday open) or fewer than 45 M1 bars.
- ATR = mean high minus low of the last 20 complete M15 bars that closed at or before the entry.
- Exit A: close at the last M1 close of the 60 minutes after entry.
- Exit B: stop 1 ATR, target 1.5 ATR, 60-minute cap. If stop and target fall in one M1 bar, the stop is assumed first.
- At most one trade per candidate per day (F1: one per hour slot per day). Cost $0.47 per round trip in both years.
  The 2025 spread was 27 to 33 points against 34 now, so this is slightly conservative for 2025.

## Candidate families (64 tries: 32 signals times 2 exits)

- F1 hour of day (24 signals). Enter at minute 0 of each broker-clock hour (Europe/Athens, follows EU summer time).
  The side for each hour is the sign of its 2025 exit-A mean gross. It is learned on 2025 and fixed for 2026.
- F2 opening range (4 signals). Range = high and low of the first 30 minutes after London 08:00 local or New York 08:20
  local (COMEX open). In the next 120 minutes, the first M1 close outside the range triggers an entry at the next open,
  either with the break (follow) or against it (fade).
- F3 Asian range at London (2 signals). Range = high and low of the Tokyo session, 09:00 to 15:00 Tokyo time. Between
  08:00 and 12:00 London local, the first M1 close outside it triggers follow or fade, as in F2.
- F4 prior-day high and low (2 signals). Prior day = the previous broker-clock day's high and low.
  Break: the first M1 close above the prior high (long) or below the prior low (short), at the next open.
  Sweep: the first M1 high above the prior high (or low below the prior low), then within 15 M1 bars a close back inside
  goes against it (short after a high sweep, long after a low sweep), at the next open. First event of the day only.

## Search screen on 2025

A candidate goes to the 2026 test only if all hold on 2025:

1. At least 150 trades.
2. Average net per trade above 0.
3. Day-level t above 3.0 (64 tries: the Bonferroni two-sided 5% level for 64 tries is about 3.2, and 3.0 is used
   as a screen because 2026 decides).
4. Both halves of 2025 positive net.

At most 5 candidates go forward, the highest t first. If none pass, the top 3 by t are shown on 2026 as a look only,
which cannot be a pass.

## Pass bar on 2026 (the test)

A finalist passes only if all hold on 2026-01-01 to 2026-11-27:

1. At least 150 trades.
2. Average net per trade above 0.
3. Day-level t above 2.3 (one-sided 1%, which is 5% split across up to 5 finalists).
4. Both halves of 2026 positive net.
5. Net above the 95th percentile of the same entries with random sides (200 seeds).

A pass is still not a live strategy. It needs a forward test on data after 2026-11-27 before anything else.
Versions tried: 1. If none pass, the search is rejected and the stop rule applies.

## Result (2026-11-28): rejected

No candidate passed the 2025 screen. The best was hour 22 broker time, long, 1-hour hold: 228 trades, net +$0.87,
t 2.02. The top 3 were shown on 2026 as a look only. Hour 22 long had net +$0.32, t 0.27, halves +$2.06 / -$1.22. Its
1:1.5 version had net +$0.04. Prior-day break 1:1.5 had net -$0.57. All were below the random-side 95th percentile.
Record: `results/2026-11-28_intraday_search.json`.
