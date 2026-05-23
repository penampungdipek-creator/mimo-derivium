"""
Configuration Management - Centralized config for MiMo Derivium.
Supports environment variables, YAML files, and programmatic overrides.
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ExchangeConfig:
    name: str
    api_key: str = ""
    api_secret: str = ""
    passphrase: str = ""
    testnet: bool = False
    enabled: bool = True


@dataclass
class AlertConfig:
    webhook_url: str = ""
    telegram_token: str = ""
    telegram_chat_id: str = ""
    min_usd_alert: float = 100000
    funding_alert_bps: float = 10.0
    liq_cascade_threshold: float = 0.05


@dataclass
class DeriviumConfig:
    """Main configuration for the Derivium engine."""
    log_level: str = "INFO"
    data_dir: str = "./data"
    cache_ttl: int = 300
    max_workers: int = 4
    rate_limit_per_sec: int = 20
    exchanges: list[ExchangeConfig] = field(default_factory=list)
    alerts: AlertConfig = field(default_factory=AlertConfig)
    ai_enabled: bool = True
    ai_model: str = "mimo-100t"
    ai_max_tokens: int = 4096
    mimo_api_url: str = "https://api.nousresearch.com/v1"
    mimo_api_key: str = ""

    @classmethod
    def from_env(cls) -> "DeriviumConfig":
        """Load configuration from environment variables."""
        config = cls()
        config.log_level = os.getenv("DERIVIUM_LOG_LEVEL", "INFO")
        config.data_dir = os.getenv("DERIVIUM_DATA_DIR", "./data")
        config.mimo_api_key = os.getenv("MIMO_API_KEY", "")
        config.mimo_api_url = os.getenv("MIMO_API_URL", "https://api.nousresearch.com/v1")
        config.ai_enabled = os.getenv("DERIVIUM_AI_ENABLED", "true").lower() == "true"

        exchanges = []
        for name in ["deribit", "binance", "okx", "gmx", "hyperliquid"]:
            prefix = f"DERIVIUM_{name.upper()}"
            if os.getenv(f"{prefix}_ENABLED", "true").lower() == "true":
                exchanges.append(
                    ExchangeConfig(
                        name=name,
                        api_key=os.getenv(f"{prefix}_API_KEY", ""),
                        api_secret=os.getenv(f"{prefix}_API_SECRET", ""),
                        passphrase=os.getenv(f"{prefix}_PASSPHRASE", ""),
                        testnet=os.getenv(f"{prefix}_TESTNET", "false").lower() == "true",
                    )
                )
        config.exchanges = exchanges

        config.alerts = AlertConfig(
            webhook_url=os.getenv("DERIVIUM_WEBHOOK_URL", ""),
            telegram_token=os.getenv("DERIVIUM_TELEGRAM_TOKEN", ""),
            telegram_chat_id=os.getenv("DERIVIUM_TELEGRAM_CHAT_ID", ""),
            min_usd_alert=float(os.getenv("DERIVIUM_MIN_USD_ALERT", "100000")),
        )
        return config

    def validate(self) -> list[str]:
        """Validate configuration and return list of warnings."""
        warnings = []
        if not self.mimo_api_key and self.ai_enabled:
            warnings.append("AI enabled but no MIMO_API_KEY set")
        if not self.exchanges:
            warnings.append("No exchanges configured")
        for ex in self.exchanges:
            if ex.enabled and not ex.api_key:
                warnings.append(f"Exchange {ex.name} enabled but no API key")
        if not self.alerts.webhook_url and not self.alerts.telegram_token:
            warnings.append("No alert delivery configured")
        return warnings

    def get_exchange(self, name: str) -> Optional[ExchangeConfig]:
        """Get config for a specific exchange."""
        for ex in self.exchanges:
            if ex.name == name:
                return ex
        return None

    def to_dict(self) -> dict:
        return {
            "log_level": self.log_level,
            "data_dir": self.data_dir,
            "ai_enabled": self.ai_enabled,
            "ai_model": self.ai_model,
            "exchanges": [e.name for e in self.exchanges if e.enabled],
            "alerts_configured": bool(self.alerts.webhook_url or self.alerts.telegram_token),
        }
