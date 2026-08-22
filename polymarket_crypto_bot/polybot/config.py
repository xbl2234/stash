"""Load bot configuration from a YAML file."""

from __future__ import annotations

import yaml

from polybot.bot import BotConfig
from polybot.risk.limits import RiskLimits


def load_config(path: str) -> BotConfig:
    with open(path) as f:
        raw = yaml.safe_load(f) or {}
    risk_raw = raw.pop("risk_limits", {})
    return BotConfig(risk_limits=RiskLimits(**risk_raw), **raw)
