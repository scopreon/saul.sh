import json
import logging
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .metrics import PAGE_VIEWS, PAGE_VISIBLE_SECONDS, normalise_page


# One JSON object per line on stdout, so individual visits can be queried later.
logger = logging.getLogger("telemetry")

router = APIRouter()

MAX_SECONDS = 6 * 60 * 60


class TelemetryEvent(BaseModel):
    # "view": a page was opened. "time": it was visible for `seconds`.
    event: Literal["view", "time"]
    page: str = Field(max_length=256)
    session: str = Field(max_length=64)
    seconds: float | None = Field(default=None, ge=0, le=MAX_SECONDS)
    referrer: str | None = Field(default=None, max_length=512)


@router.post("/api/telemetry", status_code=204)
async def post_telemetry(event: TelemetryEvent, request: Request) -> None:
    page = normalise_page(event.page)
    if event.event == "view":
        PAGE_VIEWS.labels(page=page).inc()
    elif event.seconds is not None:
        PAGE_VISIBLE_SECONDS.labels(page=page).inc(event.seconds)

    logger.info(
        json.dumps(
            {
                **event.model_dump(),
                "page": page,
                "raw_page": event.page,
                "ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
            }
        )
    )
