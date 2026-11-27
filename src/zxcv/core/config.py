"""Load and validate settings. Bad config stops startup (fail closed)."""

import logging
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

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

    if env_file.is_file():
        load_dotenv(env_file, override=False)
    login_text = os.environ.get("ZXCV_MT5_LOGIN", "").strip()
    try:
        expected_login = int(login_text) if login_text else None
    except ValueError:
        raise ConfigError("ZXCV_MT5_LOGIN must be a whole number") from None
    expected_server = os.environ.get("ZXCV_MT5_SERVER", "").strip() or None

    return Config(mode, symbol.strip(), log_level, expected_login, expected_server)
