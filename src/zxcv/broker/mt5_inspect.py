"""Read-only look at the MT5 terminal, account and XAUUSD symbol.

Calls only initialize, shutdown, last_error, terminal_info, account_info,
symbol_info, symbols_get and symbol_info_tick. Nothing here sends, changes
or closes an order, and nothing changes Market Watch.
"""

from zxcv.core.config import Config
from zxcv.core.logging import mask_login

TERMINAL_FIELDS = ("name", "company", "connected", "trade_allowed")
ACCOUNT_FIELDS = ("server", "currency", "leverage", "trade_allowed")
SYMBOL_FIELDS = (
    "name", "visible", "digits", "point", "spread",
    "trade_tick_size", "trade_tick_value", "trade_contract_size",
    "volume_min", "volume_max", "volume_step",
    "trade_stops_level", "trade_freeze_level",
    "filling_mode", "trade_mode", "currency_base", "currency_profit",
)
# MT5 account trade modes: 0 demo, 1 contest, 2 real.
ACCOUNT_TYPES = {0: "DEMO", 1: "CONTEST", 2: "REAL"}


def _pick(obj, fields) -> dict:
    return {f: getattr(obj, f, None) for f in fields}


def resolve_symbol(mt5, wanted: str) -> tuple[str | None, list[str]]:
    """Return (name, candidates). Name is None when none or several match: never guess."""
    if mt5.symbol_info(wanted) is not None:
        return wanted, [wanted]
    found = mt5.symbols_get(group=f"*{wanted}*") or ()
    names = sorted(s.name for s in found if s.name.upper().startswith(wanted.upper()))
    return (names[0] if len(names) == 1 else None), names


def inspect_mt5(mt5, cfg: Config) -> dict:
    report: dict = {"ok": False, "problems": []}
    if not (mt5.initialize(path=cfg.mt5_path) if cfg.mt5_path else mt5.initialize()):
        report["problems"].append(f"MT5 initialize failed: {mt5.last_error()}")
        return report
    try:
        _fill_report(mt5, cfg, report)
    finally:
        mt5.shutdown()
    report["ok"] = not report["problems"]
    return report


def _fill_report(mt5, cfg: Config, report: dict) -> None:
    problems = report["problems"]
    terminal, account = mt5.terminal_info(), mt5.account_info()
    if terminal is None or account is None:
        problems.append("terminal or account info unavailable")
        return
    report["terminal"] = _pick(terminal, TERMINAL_FIELDS)
    report["account"] = {
        **_pick(account, ACCOUNT_FIELDS),
        "login": mask_login(account.login),
        "type": ACCOUNT_TYPES.get(getattr(account, "trade_mode", None), "UNKNOWN"),
    }
    if not terminal.connected:
        problems.append("terminal is not connected to the broker")

    if cfg.expected_login is None and cfg.expected_server is None:
        report["identity"] = "not checked: ZXCV_MT5_LOGIN and ZXCV_MT5_SERVER are not set"
    else:
        if cfg.expected_login is not None and account.login != cfg.expected_login:
            problems.append("account login does not match ZXCV_MT5_LOGIN")
        if cfg.expected_server is not None and account.server != cfg.expected_server:
            problems.append("account server does not match ZXCV_MT5_SERVER")

    name, candidates = resolve_symbol(mt5, cfg.broker_symbol or cfg.symbol)
    report["symbol_candidates"] = candidates
    if name is None:
        problems.append(
            f"symbol {cfg.symbol!r} not found" if not candidates
            else f"symbol {cfg.symbol!r} is ambiguous: {candidates}"
        )
        return
    report["symbol"] = _pick(mt5.symbol_info(name), SYMBOL_FIELDS)

    tick = mt5.symbol_info_tick(name)
    if tick is None:
        problems.append("no tick for symbol: add it to Market Watch in the terminal")
        return
    # Server time is left as a raw epoch: the broker timezone is never assumed.
    report["tick"] = {"bid": tick.bid, "ask": tick.ask, "server_epoch": tick.time}
    if tick.bid <= 0 or tick.ask < tick.bid:
        problems.append("invalid or crossed quote")
