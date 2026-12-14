"""Offline deterministic unit & smoke tests for the Live Flight Tracker backend."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import Settings  # noqa: E402
from main import app, parse_states, update_trails  # noqa: E402


class TestSettingsValidation:
    """Verify Pydantic BaseSettings anonymous fallback and fail-fast validation."""

    def test_anonymous_mode_defaults(self):
        cfg = Settings(_env_file=None)
        assert cfg.opensky_username is None
        assert cfg.opensky_password is None
        assert cfg.has_opensky_credentials is False
        assert cfg.poll_interval == 10
        assert cfg.log_level == "INFO"

    def test_blank_strings_fall_back_to_anonymous(self):
        cfg = Settings(_env_file=None, opensky_username="   ", opensky_password="")
        assert cfg.opensky_username is None
        assert cfg.opensky_password is None
        assert cfg.has_opensky_credentials is False

    def test_authenticated_mode_accepts_pair(self):
        cfg = Settings(
            _env_file=None,
            opensky_username="demo-user",
            opensky_password="demo-value",
        )
        assert cfg.has_opensky_credentials is True

    def test_partial_credentials_fail_fast(self):
        with pytest.raises(ValidationError, match="OPENSKY_USERNAME"):
            Settings(
                _env_file=None, opensky_username="only-user", opensky_password=None
            )

        with pytest.raises(ValidationError, match="OPENSKY_PASSWORD"):
            Settings(
                _env_file=None, opensky_username=None, opensky_password="only-value"
            )

    def test_invalid_poll_interval_fails_fast(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, poll_interval=0)

    def test_invalid_adsb_url_fails_fast(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, adsb_api_url="not-a-url")

    def test_invalid_log_level_fails_fast(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, log_level="VERBOSE")


class TestTelemetryParsing:
    """Verify ADS-B aircraft state normalization and trail management."""

    def test_parse_states_airborne_and_ground(self):
        sample_states = [
            {
                "hex": "a1b2c3",
                "flight": "JBU1042 ",
                "r": "N589JB",
                "t": "A320",
                "alt_baro": 10000,
                "gs": 250.0,
                "geom_rate": 1000,
                "lat": 42.3656,
                "lon": -71.0096,
                "track": 270.5,
                "squawk": "1200",
            },
            {
                "hex": "d4e5f6",
                "flight": "",
                "alt_baro": "ground",
                "gs": 15.0,
                "geom_rate": 0,
                "lat": 42.3601,
                "lon": -71.0589,
                "track": 90,
            },
            # Missing coordinates should be skipped
            {"hex": "dead00", "flight": "SKIP01", "alt_baro": 5000},
            # Missing ICAO hex should be skipped
            {"hex": "   ", "lat": 42.1, "lon": -71.1},
        ]

        parsed = parse_states(sample_states)
        assert len(parsed) == 2

        airborne = parsed[0]
        assert airborne["icao"] == "a1b2c3"
        assert airborne["callsign"] == "JBU1042"
        assert airborne["on_ground"] is False
        assert airborne["altitude"] == pytest.approx(10000 / 3.28084, rel=1e-4)
        assert airborne["velocity"] == pytest.approx(250.0 * 0.514444, rel=1e-4)
        assert airborne["vertical_rate"] == pytest.approx(1000 * 0.00508, rel=1e-4)
        assert airborne["true_track"] == 270.5

        ground = parsed[1]
        assert ground["icao"] == "d4e5f6"
        assert ground["callsign"] == "UNKNOWN"
        assert ground["on_ground"] is True
        assert ground["altitude"] == 0

    def test_parse_states_empty_input(self):
        assert parse_states([]) == []
        assert parse_states(None) == []

    def test_update_trails_caps_history_and_prunes_stale(self):
        cache = {}
        for i in range(20):
            batch = [
                {"icao": "abc123", "latitude": 42.0 + i * 0.01, "longitude": -71.0}
            ]
            result = update_trails(batch, cache=cache, max_points=15)

        assert len(result[0]["trail"]) == 15
        assert result[0]["trail"][-1] == [pytest.approx(42.19), -71.0]

        # When abc123 disappears, its trail is pruned
        next_batch = [{"icao": "xyz789", "latitude": 42.5, "longitude": -71.2}]
        update_trails(next_batch, cache=cache, max_points=15)
        assert "abc123" not in cache
        assert "xyz789" in cache


class TestHttpAndWebsocketEndpoints:
    """Smoke-test FastAPI REST and WebSocket endpoints offline."""

    def test_root_and_health_endpoints(self):
        with TestClient(app) as client:
            root_resp = client.get("/")
            assert root_resp.status_code == 200
            assert root_resp.json() == {"message": "Flight Tracker API is running"}

            health_resp = client.get("/health")
            assert health_resp.status_code == 200
            payload = health_resp.json()
            assert payload["status"] == "ok"
            assert payload["auth_mode"] in {"anonymous", "authenticated"}
            assert payload["poll_interval"] >= 1

    def test_websocket_connect_and_disconnect(self):
        with TestClient(app) as client, client.websocket_connect("/ws") as ws:
            health_resp = client.get("/health")
            assert health_resp.json()["active_connections"] >= 1
            ws.close()
