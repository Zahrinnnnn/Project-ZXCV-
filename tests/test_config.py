import pytest

from zxcv.core.config import ConfigError, load_config


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("ZXCV_MT5_LOGIN", raising=False)
    monkeypatch.delenv("ZXCV_MT5_SERVER", raising=False)
    monkeypatch.delenv("ZXCV_DB_PATH", raising=False)


def write(tmp_path, text):
    path = tmp_path / "app.toml"
    path.write_text(text, encoding="utf-8")
    return path


def load(tmp_path, text, env_text=None):
    env_file = tmp_path / ".env"
    if env_text is not None:
        env_file.write_text(env_text, encoding="utf-8")
    return load_config(write(tmp_path, text), env_file)


def test_defaults_to_research_mode(tmp_path):
    cfg = load(tmp_path, 'symbol = "XAUUSD"\n')
    assert cfg.mode == "research"
    assert cfg.expected_login is None and cfg.expected_server is None


def test_repo_config_loads_in_research_mode():
    cfg = load_config()
    assert cfg.mode == "research"
    assert (cfg.broker_timezone, cfg.display_timezone) == ("Europe/Athens", "Asia/Kuala_Lumpur")


def test_env_moves_the_database(tmp_path, monkeypatch):
    cfg = load(tmp_path, 'symbol = "XAUUSD"\n', "ZXCV_DB_PATH=D:\\elsewhere\\x.db\n")
    monkeypatch.delenv("ZXCV_DB_PATH")  # load_config put it in the real environment
    assert str(cfg.db_path) == "D:\\elsewhere\\x.db"


def test_repo_config_has_the_chosen_periods():
    from datetime import date
    cfg = load_config()
    assert (cfg.data_start, cfg.research_end, cfg.validation_end) == (
        date(2023, 1, 1), date(2024, 12, 31), date(2025, 12, 31))


@pytest.mark.parametrize("text", [
    'data_start = "2025-01-01"\nresearch_end = "2024-06-30"\n',  # out of order
    'research_end = "June"\n',
])
def test_bad_period_dates_are_refused(tmp_path, text):
    with pytest.raises(ConfigError):
        load(tmp_path, 'symbol = "XAUUSD"\n' + text)


def test_unknown_time_zone_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="broker_timezone"):
        load(tmp_path, 'symbol = "XAUUSD"\nbroker_timezone = "Mars/Base"\n')


@pytest.mark.parametrize("mode", ["live", "demo", "LIVE", ""])
def test_live_and_demo_modes_are_refused(tmp_path, mode):
    with pytest.raises(ConfigError, match="not allowed"):
        load(tmp_path, f'mode = "{mode}"\nsymbol = "XAUUSD"\n')


def test_missing_file_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.toml", tmp_path / ".env")


def test_broken_toml_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="not valid TOML"):
        load(tmp_path, "mode = ")


@pytest.mark.parametrize("text", ["", 'symbol = ""\n', "symbol = 5\n"])
def test_bad_symbol_is_refused(tmp_path, text):
    with pytest.raises(ConfigError, match="symbol"):
        load(tmp_path, text)


def test_bad_log_level_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="log_level"):
        load(tmp_path, 'symbol = "XAUUSD"\nlog_level = "LOUD"\n')


def test_account_values_come_from_env_file(tmp_path, monkeypatch):
    cfg = load(tmp_path, 'symbol = "XAUUSD"\n', "ZXCV_MT5_LOGIN=12345\nZXCV_MT5_SERVER=Demo-1\n")
    assert (cfg.expected_login, cfg.expected_server) == (12345, "Demo-1")
    monkeypatch.delenv("ZXCV_MT5_LOGIN")
    monkeypatch.delenv("ZXCV_MT5_SERVER")


def test_non_numeric_login_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("ZXCV_MT5_LOGIN", "abc")
    with pytest.raises(ConfigError, match="ZXCV_MT5_LOGIN"):
        load(tmp_path, 'symbol = "XAUUSD"\n')


def test_mt5_path_is_read_from_the_environment_and_is_optional(monkeypatch, tmp_path):
    none = tmp_path / "no.env"   # keep the real .env out of the test
    monkeypatch.delenv("ZXCV_MT5_PATH", raising=False)
    assert load_config(env_file=none).mt5_path is None
    monkeypatch.setenv("ZXCV_MT5_PATH", r"C:\Program Files\Other MT5\terminal64.exe")
    assert load_config(env_file=none).mt5_path == r"C:\Program Files\Other MT5\terminal64.exe"


def test_broker_symbol_is_read_from_the_environment_and_is_optional(monkeypatch, tmp_path):
    none = tmp_path / "no.env"
    monkeypatch.delenv("ZXCV_MT5_SYMBOL", raising=False)
    assert load_config(env_file=none).broker_symbol is None
    monkeypatch.setenv("ZXCV_MT5_SYMBOL", "XAUUSDc")
    assert load_config(env_file=none).broker_symbol == "XAUUSDc"
