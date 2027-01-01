import os

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from ._types import Direction, Line, LineStatusResponse, TrainArrival
from .cache import aio_cache_with_ttl


load_dotenv()

TFL_ENDPOINT = "https://api.tfl.gov.uk"

_API_KEY = os.getenv("TFL_PRIVATE")
_HEADERS = {"Cache-Control": "no-cache"} | ({"app_key": _API_KEY} if _API_KEY else {})


class UnknownStationError(Exception):
    pass


class _TFLArrival(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    # TfL leaves out the destination when it doesn't know it yet.
    destination_name: str = Field(
        default="Check front of train", alias="destinationName"
    )
    time_to_station: int = Field(alias="timeToStation")
    towards: str = ""


class _TFLLineStatus(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status: str = Field(alias="statusSeverityDescription")
    reason: str = ""


_ARRIVALS = TypeAdapter(list[_TFLArrival])


async def _get(path: str, params: dict[str, str] | None = None) -> httpx.Response:
    async with httpx.AsyncClient(base_url=TFL_ENDPOINT, headers=_HEADERS) as client:
        resp = await client.get(path, params=params)
    return resp.raise_for_status()


@aio_cache_with_ttl(ttl=9999999)
async def get_id(station_name: str) -> str:
    resp = await _get(
        "/StopPoint/Search",
        {"query": f"{station_name} Underground Station", "modes": "tube"},
    )
    matches = resp.json()["matches"]
    if len(matches) != 1:
        raise UnknownStationError(station_name)
    return matches[0]["id"]


@aio_cache_with_ttl(ttl=10)
async def get_arrivals(
    station_name: str, line: Line, direction: Direction = "all"
) -> list[TrainArrival]:
    station_id = await get_id(station_name)
    resp = await _get(f"/Line/{line}/Arrivals/{station_id}", {"direction": direction})
    return [
        TrainArrival(
            destination=arrival.destination_name,
            time=arrival.time_to_station,
            via=arrival.towards,
        )
        for arrival in _ARRIVALS.validate_json(resp.content)
    ]


@aio_cache_with_ttl(ttl=30)
async def get_line_status(line: Line) -> LineStatusResponse:
    resp = await _get(f"/Line/{line}/Status")
    status = _TFLLineStatus.model_validate(resp.json()[0]["lineStatuses"][0])
    return LineStatusResponse(status=status.status, description=status.reason)
