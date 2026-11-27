"""Load and validate settings. Bad config stops startup (fail closed)."""

import logging
import os
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
# Demo and live modes are not built yet, so they are refused, not ignored.
ALLOWED_MODES = ("research", "simulation")


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    mode: str
    symbol: str
    log_level: str
    expected_login: int | None
    expected_server: str | None
    db_path: Path = ROOT / "data" / "zxcv.db"
    broker_timezone: str = "Europe/Athens"
    display_timezone: str = "Asia/Kuala_Lumpur"
    data_start: date = date(2024, 11, 15)
    research_end: date = date(2025, 6, 30)
    validation_end: date = date(2025, 12, 31)
    mt5_path: str | None = None   # terminal64.exe to attach to, when more than one MT5 is installed
    broker_symbol: str | None = None   # exact broker symbol, when the name matches more than one (never guessed)


def _date(raw: dict, key: str, default: date) -> date:
    try:
        return date.fromisoformat(str(raw.get(key, default)))
    except ValueError:
        raise ConfigError(f"{key} must be a date like 2024-01-01") from None


def _zone_name(raw: dict, key: str, default: str) -> str:
    name = raw.get(key, default)
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        raise ConfigError(f"{key} {name!r} is not a valid IANA time zone name") from None
    return name


def load_config(path: Path | None = None, env_file: Path | None = None) -> Config:
    path = path or ROOT / "config" / "app.toml"
    env_file = env_file or ROOT / ".env"
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"config file is not valid TOML: {exc}") from exc

    mode = raw.get("mode", "research")
    if mode not in ALLOWED_MODES:
        raise ConfigError(f"mode {mode!r} is not allowed, use one of {ALLOWED_MODES}")

    symbol = raw.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ConfigError("symbol must be a non-empty string")

    log_level = str(raw.get("log_level", "INFO")).upper()
    if log_level not in logging.getLevelNamesMapping():
        raise ConfigError(f"log_level {log_level!r} is not a valid level")

    db_text = raw.get("db_path", "data/zxcv.db")
    if not isinstance(db_text, str) or not db_text.strip():
        raise ConfigError("db_path must be a non-empty string")
    broker_timezone = _zone_name(raw, "broker_timezone", "Europe/Athens")
    display_timezone = _zone_name(raw, "display_timezone", "Asia/Kuala_Lumpur")
    data_start = _date(raw, "data_start", date(2024, 11, 15))
    research_end = _date(raw, "research_end", date(2025, 6, 30))
    validation_end = _date(raw, "validation_end", date(2025, 12, 31))
    if not data_start < research_end < validation_end:
        raise ConfigError("dates must satisfy data_start < research_end < validation_end")

    if env_file.is_file():
        load_dotenv(env_file, override=False)
    # The environment can move the database out of a synced folder such as OneDrive.
    db_path = Path(os.environ.get("ZXCV_DB_PATH", "").strip() or ROOT / db_text)
    login_text = os.environ.get("ZXCV_MT5_LOGIN", "").strip()
    try:
        expected_login = int(login_text) if login_text else None
    except ValueError:
        raise ConfigError("ZXCV_MT5_LOGIN must be a whole number") from None
    expected_server = os.environ.get("ZXCV_MT5_SERVER", "").strip() or None

    return Config(mode, symbol.strip(), log_level, expected_login, expected_server,
                  db_path, broker_timezone, display_timezone,
                  data_start, research_end, validation_end,
                  os.environ.get("ZXCV_MT5_PATH", "").strip() or None,
                  os.environ.get("ZXCV_MT5_SYMBOL", "").strip() or None)
