import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse, Response
from prometheus_fastapi_instrumentator import Instrumentator
from starlette.websockets import WebSocketDisconnect

from ._types import Direction
from .logging import LOGGING_CONFIG
from .metrics import WEBSOCKET_CONNECTIONS
from .settings import (
    BACKEND_PORT,
    BACKEND_RELOAD,
    CV_PATH,
    CV_SYNC_INTERVAL,
    CV_URL,
)
from .telemetry import router as telemetry_router
from .tfl import get_arrivals, get_line_status


logger = logging.getLogger(__name__)


async def _sync_cv() -> None:
    """Download the CV PDF from GitHub on a loop."""
    async with httpx.AsyncClient() as client:
        while True:
            try:
                resp = await client.get(CV_URL, follow_redirects=True)
                resp.raise_for_status()
                CV_PATH.write_bytes(resp.content)
                logger.info("CV synced successfully")
            except Exception:
                logger.exception("Failed to sync CV")
            await asyncio.sleep(CV_SYNC_INTERVAL)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(_sync_cv())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)
app.include_router(telemetry_router)

# Request count / latency per endpoint, served at /metrics for Prometheus.
# nginx only proxies /api/ and /ws/, so /metrics is reachable on the internal
# Docker network but not from the internet.
Instrumentator(excluded_handlers=["/health", "/metrics"]).instrument(app).expose(
    app, include_in_schema=False
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/api/cv", response_model=None)
def get_cv() -> FileResponse | Response:
    if not CV_PATH.exists():
        return Response(status_code=503, content="CV not yet available")
    return FileResponse(
        CV_PATH,
        media_type="application/pdf",
    )


@app.websocket("/ws/arrivals/{station}/{line}")
@app.websocket("/ws/arrivals/{station}/{line}/{direction}")
async def ws_get_arrivals(
    websocket: WebSocket, station: str, line: str, direction: Direction | None = None
) -> None:
    await websocket.accept()
    logger.info("Opened connection")
    open_connections = WEBSOCKET_CONNECTIONS.labels(endpoint="arrivals")
    open_connections.inc()
    try:
        while True:
            raw_data = await get_arrivals(station, line, direction)
            data = [model.model_dump_json() for model in raw_data]
            await websocket.send_text("\n".join(data))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        logger.info("Closed connection")
    finally:
        open_connections.dec()


@app.websocket("/ws/status/{line}")
async def ws_get_status(
    websocket: WebSocket,
    line: str,
) -> None:
    await websocket.accept()
    logger.info("Opened connection")
    open_connections = WEBSOCKET_CONNECTIONS.labels(endpoint="status")
    open_connections.inc()
    try:
        while True:
            raw_data = await get_line_status(line)
            await websocket.send_text(raw_data.model_dump_json())
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        logger.info("Closed connection")
    finally:
        open_connections.dec()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.backend.main:app",
        port=BACKEND_PORT,
        reload=BACKEND_RELOAD,
        host="0.0.0.0",
        log_config=LOGGING_CONFIG,
        # Only nginx can reach the backend, so trust its X-Forwarded-For:
        # request.client and the access log then show the visitor's IP.
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
