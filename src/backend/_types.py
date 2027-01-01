from typing import Literal

from pydantic import BaseModel


Direction = Literal["inbound", "outbound", "all"]
Line = Literal[
    "bakerloo",
    "central",
    "circle",
    "district",
    "hammersmith-city",
    "jubilee",
    "metropolitan",
    "northern",
    "piccadilly",
    "victoria",
    "waterloo-city",
]


class TrainArrival(BaseModel):
    time: int
    destination: str
    via: str


class LineStatusResponse(BaseModel):
    status: str
    description: str
