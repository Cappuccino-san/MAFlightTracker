"""Validated application configuration for the Live Flight Tracker backend."""

from functools import lru_cache
from typing import Literal, Optional

from pydantic import AnyHttpUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and optional `.env` files.

    Supports graceful anonymous-mode operation when OpenSky credentials are omitted,
    while failing fast if partial credentials or malformed parameters are supplied.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    opensky_username: Optional[str] = Field(
        default=None,
        description="Optional OpenSky Network username for authenticated route lookups.",
    )
    opensky_password: Optional[str] = Field(
        default=None,
        description="Optional OpenSky Network password paired with OPENSKY_USERNAME.",
    )
    adsb_api_url: AnyHttpUrl = Field(
        default="https://api.adsb.lol/v2/point/42.36/-71.05/100",
        description="Primary ADS-B feed URL centered on Massachusetts airspace.",
    )
    poll_interval: int = Field(
        default=10,
        ge=1,
        le=300,
        description="Polling interval in seconds (1-300).",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Backend logging verbosity.",
    )
    cors_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed CORS origins.",
    )

    @field_validator("opensky_username", "opensky_password", mode="before")
    @classmethod
    def _empty_str_to_none(cls, value: Optional[str]) -> Optional[str]:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="after")
    def _validate_opensky_pair(self) -> "Settings":
        has_user = self.opensky_username is not None
        has_pass = self.opensky_password is not None
        if has_user != has_pass:
            raise ValueError(
                "Both OPENSKY_USERNAME and OPENSKY_PASSWORD must be set together, "
                "or both omitted for anonymous mode."
            )
        return self

    @property
    def has_opensky_credentials(self) -> bool:
        """Return True when both OpenSky credentials are configured."""
        return bool(self.opensky_username and self.opensky_password)

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed list of CORS origins."""
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached validated Settings instance."""
    return Settings()
