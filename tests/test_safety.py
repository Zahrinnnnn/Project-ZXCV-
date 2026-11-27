import json
import logging
from pathlib import Path

from zxcv import main as app
from zxcv.core.config import ROOT
from zxcv.core.logging import JsonFormatter, mask_login, redact

# Calls that send, change or close orders. None may appear in the source.
ORDER_CALLS = ("order_send", "order_check", "positions_close", "symbol_select")


def test_no_order_calls_in_source():
    files = [*Path(ROOT, "src").rglob("*.py"), *Path(ROOT, "scripts").rglob("*.py")]
    for file in files:
        text = file.read_text(encoding="utf-8")
        for call in ORDER_CALLS:
            assert f"mt5.{call}" not in text, f"{call} found in {file}"


def test_startup_is_research_mode(capsys):
    assert app.main() == 0
    assert "RESEARCH" in capsys.readouterr().out


def test_startup_stops_on_bad_config(monkeypatch, capsys):
    def boom():
        raise app.ConfigError("bad")

    monkeypatch.setattr(app, "load_config", boom)
    assert app.main() == 2
    assert "config error" in capsys.readouterr().err


def test_redact_hides_secrets():
    assert redact({"password": "x", "login": 1, "mode": "research"}) == {
        "password": "***", "login": "***", "mode": "research",
    }
    assert mask_login(12345678) == "***678"


def test_log_line_is_json_without_secrets():
    record = logging.LogRecord("zxcv", logging.INFO, "f", 1, "startup", None, None)
    record.fields = {"password": "hunter2", "mode": "research"}
    line = JsonFormatter().format(record)
    assert "hunter2" not in line
    assert json.loads(line)["mode"] == "research"
