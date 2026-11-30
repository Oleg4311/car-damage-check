from typing import Literal

from pydantic import BaseModel


class BBox(BaseModel):
    """Прямоугольник в долях ширины и высоты фотографии (от 0 до 1)."""

    x: float
    y: float
    width: float
    height: float


class Finding(BaseModel):
    partId: str
    partLabel: str
    damageId: str
    damageLabel: str
    score: float
    box: BBox


class PartSummary(BaseModel):
    id: str
    label: str
    status: Literal["Бита", "Не бита", "Не видно"]
    score: float | None
    damages: list[str]
    zones: list[str]


class PhotoResult(BaseModel):
    name: str
    findings: list[Finding]
    # Заполняется только для примеров, которые сервер рисует сам (data URL).
    image: str | None = None


class AnalyzeResponse(BaseModel):
    # model: ответ нейросетей; hand_labeled_example: маски нарисованы вручную.
    source: Literal["model", "hand_labeled_example"]
    photos: list[PhotoResult]
    parts: list[PartSummary]
    finalScore: float | None


class StatusResponse(BaseModel):
    mode: Literal["model", "demo"]
    problems: list[str]
    maxFiles: int
    maxFileMb: int
