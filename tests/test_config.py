import pytest

from zxcv.core.config import ConfigError, load_config


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("ZXCV_MT5_LOGIN", raising=False)
    monkeypatch.delenv("ZXCV_MT5_SERVER", raising=False)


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
