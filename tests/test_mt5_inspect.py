from types import SimpleNamespace as NS

from zxcv.broker.mt5_inspect import inspect_mt5, resolve_symbol
from zxcv.core.config import Config


class FakeMt5:
    """Stands in for the MetaTrader5 module. Any call not defined here fails the test."""

    def __init__(self, init_ok=True, login=111222, server="Demo-1", symbols=("XAUUSD",),
                 tick=NS(bid=2000.0, ask=2000.3, time=1_700_000_000), connected=True):
        self.init_ok, self.login, self.server = init_ok, login, server
        self.symbols, self.tick, self.connected = symbols, tick, connected
        self.closed = False

    def initialize(self):
        return self.init_ok

    def last_error(self):
        return (-10003, "IPC initialize failed")

    def shutdown(self):
        self.closed = True

    def terminal_info(self):
        return NS(name="MT5", company="Broker", connected=self.connected, trade_allowed=False)

    def account_info(self):
        return NS(login=self.login, server=self.server, currency="USD", leverage=100,
                  trade_allowed=True, trade_mode=0)

    def symbol_info(self, name):
        return NS(name=name, visible=True, digits=2, point=0.01) if name in self.symbols else None

    def symbols_get(self, group):
        return tuple(NS(name=s) for s in self.symbols)

    def symbol_info_tick(self, name):
        return self.tick


def cfg(login=None, server=None):
    return Config("research", "XAUUSD", "INFO", login, server)


def test_happy_path_and_login_is_masked():
    mt5 = FakeMt5()
    report = inspect_mt5(mt5, cfg(login=111222, server="Demo-1"))
    assert report["ok"], report["problems"]
    assert report["account"]["login"] == "***222"
    assert report["account"]["type"] == "DEMO"
    assert report["tick"]["server_epoch"] == 1_700_000_000
    assert mt5.closed


def test_identity_not_set_is_reported_not_failed():
    report = inspect_mt5(FakeMt5(), cfg())
    assert report["ok"] and "not checked" in report["identity"]


def test_wrong_login_fails():
    report = inspect_mt5(FakeMt5(), cfg(login=999))
    assert not report["ok"] and "login" in report["problems"][0]


def test_wrong_server_fails():
    report = inspect_mt5(FakeMt5(), cfg(server="Live-9"))
    assert not report["ok"] and "server" in report["problems"][0]


def test_init_failure_fails_closed():
    report = inspect_mt5(FakeMt5(init_ok=False), cfg())
    assert not report["ok"] and "initialize failed" in report["problems"][0]


def test_disconnected_terminal_fails():
    assert not inspect_mt5(FakeMt5(connected=False), cfg())["ok"]


def test_suffix_symbol_is_found():
    assert resolve_symbol(FakeMt5(symbols=("XAUUSDm",)), "XAUUSD") == ("XAUUSDm", ["XAUUSDm"])


def test_several_matches_are_not_guessed():
    name, found = resolve_symbol(FakeMt5(symbols=("XAUUSD.a", "XAUUSDm")), "XAUUSD")
    assert name is None and len(found) == 2
    report = inspect_mt5(FakeMt5(symbols=("XAUUSD.a", "XAUUSDm")), cfg())
    assert not report["ok"] and "ambiguous" in report["problems"][0]


def test_missing_symbol_fails():
    assert not inspect_mt5(FakeMt5(symbols=()), cfg())["ok"]


def test_no_tick_fails():
    assert not inspect_mt5(FakeMt5(tick=None), cfg())["ok"]


def test_crossed_quote_fails():
    bad = NS(bid=2001.0, ask=2000.0, time=1)
    assert not inspect_mt5(FakeMt5(tick=bad), cfg())["ok"]
