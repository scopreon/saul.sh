import json
import logging
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field, ValidationError

from .metrics import PAGE_VIEWS, PAGE_VISIBLE_SECONDS, normalise_page


# One JSON object per line on stdout, so individual visits can be queried later.
logger = logging.getLogger("telemetry")

router = APIRouter()

MAX_BODY_BYTES = 4096
MAX_SECONDS = 6 * 60 * 60


class TelemetryEvent(BaseModel):
    # "view": a page was opened. "time": it was visible for `seconds`.
    event: Literal["view", "time"]
    page: str = Field(max_length=256)
    session: str = Field(max_length=64)
    seconds: float | None = Field(default=None, ge=0, le=MAX_SECONDS)
    referrer: str | None = Field(default=None, max_length=512)


@router.post("/api/telemetry", status_code=204)
async def post_telemetry(request: Request) -> Response:
    # The frontend sends with navigator.sendBeacon, which posts text/plain, so
    # the JSON body is parsed by hand rather than as a typed body parameter.
    body = await request.body()
    if len(body) > MAX_BODY_BYTES:
        return Response(status_code=413)
    try:
        event = TelemetryEvent.model_validate_json(body)
    except ValidationError:
        return Response(status_code=400)

    page = normalise_page(event.page)
    if event.event == "view":
        PAGE_VIEWS.labels(page=page).inc()
    elif event.seconds is not None:
        PAGE_VISIBLE_SECONDS.labels(page=page).inc(event.seconds)

    logger.info(
        json.dumps(
            {
                "event": event.event,
                "page": page,
                "raw_page": event.page,
                "seconds": event.seconds,
                "session": event.session,
                "referrer": event.referrer,
                "ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
            }
        )
    )
    return Response(status_code=204)
