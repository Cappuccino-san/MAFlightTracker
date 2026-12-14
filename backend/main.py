import asyncio
import logging
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

try:
    from config import get_settings
except ImportError:
    from backend.config import get_settings

settings = get_settings()

logging.basicConfig(level=getattr(logging, settings.log_level, logging.INFO))
logger = logging.getLogger(__name__)

OPENSKY_USERNAME = settings.opensky_username
OPENSKY_PASSWORD = settings.opensky_password
OPENSKY_URL = str(settings.adsb_api_url)
# Bounding box for Massachusetts (including Martha's Vineyard and Nantucket)
PARAMS = {}
POLL_INTERVAL = settings.poll_interval  # Seconds


# Store active websocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("Client connected. Total clients: %d", len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(
                "Client disconnected. Total clients: %d", len(self.active_connections)
            )

    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception as e:  # noqa: BLE001
                logger.error("Error sending to client: %s", e)
                self.disconnect(connection)


manager = ConnectionManager()
metadata_cache = {}
trail_cache = {}


async def fetch_metadata(icao: str, callsign: str):
    # Fetch aircraft info from hexdb
    aircraft_info = {}
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://hexdb.io/api/v1/aircraft/{icao}", timeout=5.0
            )
            if resp.status_code == 200:
                aircraft_info = resp.json()
    except (httpx.HTTPError, ValueError) as e:
        logger.warning("Failed to fetch hexdb for %s: %s", icao, e)

    # Fetch route info from OpenSky (authenticated if credentials provided, else anonymous)
    route_info = {}
    if callsign and callsign != "UNKNOWN":
        try:
            auth = (
                (settings.opensky_username, settings.opensky_password)
                if settings.has_opensky_credentials
                else None
            )
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    f"https://opensky-network.org/api/routes?callsign={callsign}",
                    auth=auth,
                    timeout=5.0,
                )
                if resp.status_code == 200:
                    route_info = resp.json()
        except (httpx.HTTPError, ValueError) as e:
            logger.warning("Failed to fetch route for %s: %s", callsign, e)

    metadata_cache[icao] = {
        "registration": aircraft_info.get("Registration", "N/A"),
        "manufacturer": aircraft_info.get("Manufacturer", "N/A"),
        "model": aircraft_info.get("ICAOTypeCode", "N/A"),
        "operator": aircraft_info.get("RegisteredOwners", "N/A"),
        "route": route_info.get("route", []),
    }
    logger.info("Cached metadata for %s (%s)", icao, callsign)


def parse_states(states: list) -> list:
    if not states:
        return []

    parsed = []
    for s in states:
        try:
            icao = str(s.get("hex", "")).strip()
            if not icao:
                continue
            callsign = str(s.get("flight", "")).strip() or "UNKNOWN"

            registration = s.get("r", "N/A")
            model = s.get("t", "N/A")

            alt_baro = s.get("alt_baro")
            altitude = alt_baro / 3.28084 if isinstance(alt_baro, (int, float)) else 0

            gs = s.get("gs")
            velocity = gs * 0.514444 if isinstance(gs, (int, float)) else 0

            geom_rate = s.get("geom_rate")
            vertical_rate = (
                geom_rate * 0.00508 if isinstance(geom_rate, (int, float)) else 0
            )

            lat = s.get("lat")
            lon = s.get("lon")
            if lat is None or lon is None:
                continue

            parsed.append(
                {
                    "icao": icao,
                    "callsign": callsign,
                    "country": "Unknown",
                    "longitude": lon,
                    "latitude": lat,
                    "altitude": altitude,
                    "on_ground": alt_baro == "ground",
                    "velocity": velocity,
                    "true_track": s.get("track", 0),
                    "vertical_rate": vertical_rate,
                    "squawk": s.get("squawk", "N/A"),
                    "registration": registration,
                    "manufacturer": "N/A",
                    "model": model,
                    "operator": "N/A",
                    "route": [],
                }
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.debug("Skipping malformed aircraft state: %s", e)
            continue
    return parsed


def update_trails(
    parsed_data: list, cache: dict | None = None, max_points: int = 15
) -> list:
    """Update rolling position trails per aircraft and prune stale ICAO entries."""
    target_cache = trail_cache if cache is None else cache
    current_icaos = set()
    for f in parsed_data:
        icao = f["icao"]
        current_icaos.add(icao)
        if icao not in target_cache:
            target_cache[icao] = []
        if f["latitude"] is not None and f["longitude"] is not None:
            point = [f["latitude"], f["longitude"]]
            if not target_cache[icao] or target_cache[icao][-1] != point:
                target_cache[icao].append(point)
            if len(target_cache[icao]) > max_points:
                target_cache[icao].pop(0)
        f["trail"] = list(target_cache[icao])

    stale = [icao for icao in target_cache if icao not in current_icaos]
    for icao in stale:
        del target_cache[icao]

    return parsed_data


async def poll_opensky():
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json",
    }
    async with httpx.AsyncClient(headers=headers) as client:
        while True:
            if manager.active_connections:
                try:
                    logger.info("Polling ADSB.lol API...")
                    response = await client.get(OPENSKY_URL, timeout=10.0)
                    if response.status_code == 200:
                        data = response.json()
                        states = data.get("ac", [])
                        parsed_data = update_trails(parse_states(states))
                        logger.info("Found %d flights in radius.", len(parsed_data))
                        await manager.broadcast(
                            {"type": "flights_update", "data": parsed_data}
                        )
                    else:
                        raise RuntimeError(
                            f"ADSB.lol API error: {response.status_code}"
                        )
                except (httpx.HTTPError, RuntimeError, ValueError) as e:
                    logger.error("Error fetching data: %s", e)

            await asyncio.sleep(POLL_INTERVAL)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(poll_opensky())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Live Flight Tracker API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection open while server broadcasts telemetry updates
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:  # noqa: BLE001
        logger.error("WebSocket error: %s", e)
        manager.disconnect(websocket)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "auth_mode": "authenticated"
        if settings.has_opensky_credentials
        else "anonymous",
        "poll_interval": settings.poll_interval,
        "active_connections": len(manager.active_connections),
    }


@app.get("/")
def read_root():
    return {"message": "Flight Tracker API is running"}
