# S005: Monte Carlo random-walk null (a check of our method, not a strategy)

**Version:** 0.1 (2026-11-27). **Status: DRAFT, waiting for the user's approval. No code before approval.**
**Follows:** PRD section 10, adapted. No trading rules here, so the entry, exit, stop and sizing items are "unchanged from S004".
**Search rule:** this is not a new trading idea, so the stop rule is not triggered. The user asked for it on 2026-11-27.

## 1. Question

If gold were a pure random walk with our costs, how often would our step 0 procedure still say "pass"? That is the false-positive rate of the procedure. It checks the method. It says nothing about whether gold has an edge.

## 2. What is run

The S004 step 0 pipeline exactly as it stands (`research/volstructures.py`, `scripts/structure_study.py`): monthly walk-forward V001 forecast, gates, structures A and B, conservative and optimistic rules, `summarize` and `passes`. Fed with synthetic M1 bars instead of real ones. Nothing is changed or tuned: not the rules, not the pass bar, not the costs. Real-data S004 result stays the reference.

## 3. Null model 1 (the only one in v0.1): IID random walk

- Same timestamps as the real research bars (so closures, sessions and the 121-day span match). Spread is the real spread column, 34 points.
- One-minute close changes are independent and identical, zero mean, Student-t with 3 degrees of freedom (fat tails like gold), scaled so the standard deviation equals the real research-period one-minute standard deviation. Open, high, low built from a fixed within-minute rule (an ordinary Brownian-bridge range from the same volatility), fixed before the run.
- Seeds 1 to N, one path per seed. N = 500 if one path runs in under a minute, else as many as fit in an hour of runtime. Fixed before the run, and reported.
- Constant volatility in time. So the V001 forecast has nothing to find, and the spread gate stays nearly constant. This model cannot test the gate or the forecast. That is a stated limit.

## 4. Outputs per path and overall

Per path and per structure (A, B, both rules): trades, gross net per trade (before cost), net per trade, win rate, profit factor, Sharpe (daily), max drawdown, day-level t, and whether it passes the S004 bar. Overall: the share of paths that pass, with a 95% upper bound (if zero pass out of N, the bound is 3 / N), and the distribution of net and of t per structure.

## 5. What counts as success for S005 itself (fixed now)

1. **Simulator sanity:** gross net per trade, averaged over paths, is within 2 standard errors of zero, and net per trade averages about minus one round-trip cost. If not, the simulator or the cost model has a bias, and that is a finding to fix before trusting any S004 or earlier number.
2. **Procedure check:** the share of paths passing the S004 bar is at most 1%, and the day-level t of net per trade on the null is not fatter-tailed than a normal (checked by the share of paths with t above 3).
3. If check 2 fails, our pass bar is too loose, and past "passes" (V001 is not a strategy) and future ones need a tighter bar. If both succeed, the method is not fooled by a plain random walk. This is not evidence of an edge.

## 6. Comparison with real data

Put the real S004 numbers beside the null distribution (where does -$0.98 and -$0.45 sit among the null paths). The real results were negative, so a null that sits near them says the real losses look like a random walk plus cost.
The earlier S001 to S003 tests are not rerun on the null (separate code, no gain here). Their real-data placebos stay as they are.

## 7. Deliverables

Reproducible script with seeds, a CSV of per-path results, a text summary with the histogram bins printed, a record in `results/`. **Plots need `matplotlib` (not installed here), which means `dev-new-dependency` and the user's yes. Until then, no plots.**

## 8. Boundaries

No new trading engine. No parameter search. No second instrument or feed. No change to any existing rule. A success is not evidence of a trading edge.

## 9. Null model 2 (not in v0.1): volatility-clustered random walk

Random direction, volatility following a fitted pattern like gold's. Added only as its own version, after model 1 is run and checked. Its use: tell apart a strategy that finds direction from one that rides volatility structure, and test the gate and V001 properly.

## Known limits

- Only the S004 procedure is checked. It does not measure how many ideas we tried (four rejected, one search), so a pass on a later idea would still need a multiple-testing allowance.
- A null with a fixed distribution assumption (t with 3 degrees of freedom, constant volatility) may differ from gold in ways that matter. Model 2 narrows this, it does not close it.
- One year of real volatility is the calibration, with a strong trend year in it.
