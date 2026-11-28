"""S017: two statistical regime detectors for intraday bars (bullish, bearish, ranging). See docs/strategies/S017.

Model H: three-state Gaussian hidden Markov model on volatility-standardised returns, forward filter only.
Model T: t-statistic of the slope of log price over the last 16 bars.
Both use only bars up to the current one. Numpy only, no new dependency.
"""

import numpy as np
import pandas as pd

BAR = pd.Timedelta(minutes=15)
VOL_SPAN = 96            # spec: trailing volatility span in bars
SLOPE_BARS = 16          # spec: 4 hours of M15
SLOPE_T = 2.0            # spec
STATES = ("bearish", "ranging", "bullish")
INIT_MEANS, INIT_STAY = (-0.5, 0.0, 0.5), 0.9      # spec: fixed starting point for EM
EM_ITERATIONS = 100
MIN_VAR = 1e-3


def contiguous(index: pd.DatetimeIndex, n: int) -> np.ndarray:
    """True where the last n bars (this one and n-1 before) are each exactly one bar apart."""
    step = pd.Series(index.to_series().diff() == BAR, index=index).astype(int)
    return (step.rolling(n - 1).sum() == n - 1).to_numpy() if n > 1 else np.ones(len(index), dtype=bool)


def standardized_returns(close: pd.Series) -> pd.Series:
    """Log return over the bar divided by volatility known before it. Blank across a gap or before volatility exists."""
    r = np.log(close).diff().where(contiguous(close.index, 2))
    var = (r ** 2).ewm(span=VOL_SPAN, min_periods=VOL_SPAN // 2).mean().shift(1)
    return r / np.sqrt(var)


def _density(x: float, mean: np.ndarray, var: np.ndarray) -> np.ndarray:
    return np.exp(-0.5 * (x - mean) ** 2 / var) / np.sqrt(2 * np.pi * var) + 1e-300


def fit_hmm(obs: np.ndarray) -> dict:
    """Baum-Welch on one concatenated series (no blanks). Returns means, variances, transition matrix, sorted by mean."""
    k = len(STATES)
    mean, var = np.array(INIT_MEANS), np.ones(k)
    trans = np.full((k, k), (1 - INIT_STAY) / (k - 1))
    np.fill_diagonal(trans, INIT_STAY)
    pi = np.full(k, 1 / k)
    n = len(obs)
    for _ in range(EM_ITERATIONS):
        b = np.stack([_density(x, mean, var) for x in obs])                       # (n, k)
        alpha, beta, scale = np.zeros((n, k)), np.ones((n, k)), np.zeros(n)
        alpha[0] = pi * b[0]
        scale[0] = alpha[0].sum()
        alpha[0] /= scale[0]
        for t in range(1, n):
            alpha[t] = (alpha[t - 1] @ trans) * b[t]
            scale[t] = alpha[t].sum()
            alpha[t] /= scale[t]
        for t in range(n - 2, -1, -1):
            beta[t] = trans @ (b[t + 1] * beta[t + 1]) / scale[t + 1]
        gamma = alpha * beta
        gamma /= gamma.sum(1, keepdims=True)
        xi = (alpha[:-1, :, None] * trans[None] * (b[1:] * beta[1:])[:, None, :] / scale[1:, None, None]).sum(0)
        pi = gamma[0]
        trans = xi / xi.sum(1, keepdims=True)
        weight = gamma.sum(0)
        mean = gamma.T @ obs / weight
        var = np.maximum(gamma.T @ obs ** 2 / weight - mean ** 2, MIN_VAR)
    order = np.argsort(mean)
    return {"mean": mean[order], "var": var[order], "trans": trans[np.ix_(order, order)],
            "log_likelihood": float(np.log(scale).sum())}


def filter_hmm(obs: np.ndarray, params: dict) -> np.ndarray:
    """Forward filter with frozen parameters. P(state now | observations up to now). A blank observation only moves time on."""
    mean, var, trans = params["mean"], params["var"], params["trans"]
    k = len(mean)
    probs = np.zeros((len(obs), k))
    state = np.full(k, 1 / k)
    for t, x in enumerate(obs):
        state = state @ trans
        if not np.isnan(x):
            state = state * _density(x, mean, var)
        state /= state.sum()
        probs[t] = state
    return probs


def label_hmm(close: pd.Series, params: dict) -> pd.Series:
    """Most likely state per bar, named by fitted mean. Blank until volatility exists."""
    z = standardized_returns(close)
    probs = filter_hmm(z.to_numpy(), params)
    names = np.array(STATES)[probs.argmax(1)]
    first_valid = z.first_valid_index()
    out = pd.Series(names, index=close.index, dtype=object)
    return out.where(close.index >= first_valid) if first_valid is not None else out.where(False)


def label_slope(close: pd.Series) -> pd.Series:
    """Bullish, bearish or ranging from the slope t-statistic of log price over the last 16 bars."""
    y = np.log(close.to_numpy())
    windows = np.lib.stride_tricks.sliding_window_view(y, SLOPE_BARS)
    x = np.arange(SLOPE_BARS) - (SLOPE_BARS - 1) / 2
    sxx = (x ** 2).sum()
    slope = windows @ x / sxx
    resid = windows - windows.mean(1, keepdims=True) - slope[:, None] * x
    se = np.sqrt((resid ** 2).sum(1) / (SLOPE_BARS - 2) / sxx)
    t = np.full(len(y), np.nan)
    t[SLOPE_BARS - 1:] = np.divide(slope, se, out=np.full_like(slope, np.nan), where=se > 0)
    t[~contiguous(close.index, SLOPE_BARS)] = np.nan
    label = np.where(t > SLOPE_T, "bullish", np.where(t < -SLOPE_T, "bearish", "ranging")).astype(object)
    return pd.Series(label, index=close.index).where(~np.isnan(t))


def hourly_outcomes(close: pd.Series, label: pd.Series, ahead: int = 4) -> pd.DataFrame:
    """One row per bar that closes on the hour with a label and a clean next hour. fwd_bp is the price change in
    basis points over the next `ahead` bars, efficiency is net move over path travelled in those bars."""
    on_hour = ((close.index + BAR).minute == 0)
    step = close.diff().abs()
    path = step.rolling(ahead).sum().shift(-ahead)
    net = (close.shift(-ahead) - close).abs()
    clean = pd.Series(contiguous(close.index, ahead + 1), index=close.index).shift(-ahead, fill_value=False).astype(bool)
    frame = pd.DataFrame({"label": label, "fwd_bp": (close.shift(-ahead) / close - 1) * 1e4,
                          "efficiency": net / path}, index=close.index)
    return frame[on_hour & clean.to_numpy() & frame["label"].notna().to_numpy()].dropna()


def mean_run_bars(label: pd.Series) -> dict:
    """Mean number of consecutive bars a label lasts. A gap in time ends a run."""
    valid = label.dropna()
    new = (valid != valid.shift()) | (valid.index.to_series().diff() != BAR).to_numpy()
    runs = valid.groupby(new.cumsum()).agg(["first", "size"])
    return runs.groupby("first")["size"].mean().to_dict()


def fit_markov_switching(train_z: pd.Series) -> pd.Series:
    """S017 check of model H with statsmodels: three regimes, own mean and variance each. Returns fitted parameters."""
    from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
    np.random.seed(0)                         # statsmodels draws start values at random; fixed so the run repeats
    model = MarkovRegression(train_z.to_numpy(), k_regimes=len(STATES), trend="c", switching_variance=True)
    return pd.Series(model.fit(maxiter=200, disp=False).params, index=model.param_names)


def label_markov_switching(close: pd.Series, params: pd.Series) -> pd.Series:
    """Filtered (past-only) most likely regime with the frozen parameters, named by fitted mean. A blank return
    carries the last label forward. # shortcut: a gap keeps the old label, fine for a check, not for trading."""
    from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression
    z = standardized_returns(close).dropna()
    model = MarkovRegression(z.to_numpy(), k_regimes=len(STATES), trend="c", switching_variance=True)
    probs = model.smooth(params.to_numpy()).filtered_marginal_probabilities
    means = np.array([params[f"const[{i}]"] for i in range(len(STATES))])
    names = np.array(STATES)[np.argsort(np.argsort(means))][probs.argmax(1)]
    return pd.Series(names, index=z.index, dtype=object).reindex(close.index).ffill()
