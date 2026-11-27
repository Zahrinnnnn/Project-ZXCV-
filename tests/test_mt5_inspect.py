from types import SimpleNamespace as NS

from fake_mt5 import FakeMt5
from zxcv.broker.mt5_inspect import inspect_mt5, resolve_symbol
from zxcv.core.config import Config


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


def test_terminal_path_is_passed_to_initialize_only_when_set():
    from dataclasses import replace
    fake = FakeMt5()
    inspect_mt5(fake, replace(cfg(), mt5_path=r"C:\Other\terminal64.exe"))
    assert fake.init_path == r"C:\Other\terminal64.exe"
    plain = FakeMt5()
    inspect_mt5(plain, cfg())
    assert plain.init_path is None
