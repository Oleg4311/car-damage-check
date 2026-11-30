"""Синтетические примеры для режима без весов моделей.

Это не фотографии и не результат нейросети: картинки рисуются кодом из тех же
многоугольников, которые служат масками деталей и повреждений. Дальше маски
проходят обычную постобработку из app.utils.analysis.
"""

import base64
import io
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageDraw

from app.catalog import DAMAGE_CLASSES, DAMAGES_BY_INDEX, PARTS_BY_INDEX

WIDTH, HEIGHT = 640, 400

Polygon = list[tuple[int, int]]


def _rect(x0: int, y0: int, x1: int, y1: int) -> Polygon:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _circle(cx: int, cy: int, radius: int) -> Polygon:
    angles = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    return [(int(cx + radius * np.cos(a)), int(cy + radius * np.sin(a))) for a in angles]


@dataclass(frozen=True)
class Example:
    name: str
    # (класс детали из разметки, многоугольник); порядок задаёт перекрытие
    parts: list[tuple[str, Polygon]]
    # (класс повреждения из разметки, многоугольник)
    damages: list[tuple[str, Polygon]]


SIDE = Example(
    name="Пример 1: вид сбоку (рисунок)",
    parts=[
        ("Front-bumper", [(40, 235), (75, 225), (80, 300), (45, 295)]),
        ("Fender", [(75, 215), (200, 195), (200, 300), (80, 300)]),
        ("Front-door", [(200, 195), (320, 190), (320, 300), (200, 300)]),
        ("Back-door", [(320, 190), (440, 192), (440, 300), (320, 300)]),
        ("Quarter-panel", [(440, 192), (570, 205), (575, 300), (440, 300)]),
        ("Back-bumper", [(570, 220), (605, 232), (600, 295), (575, 300)]),
        ("Front-window", [(225, 190), (270, 120), (318, 118), (318, 188)]),
        ("Back-window", [(324, 118), (400, 122), (440, 190), (324, 188)]),
        ("Roof", [(265, 118), (285, 100), (385, 102), (410, 122)]),
        ("Rocker-panel", _rect(200, 300, 440, 318)),
        ("Front-wheel", _circle(140, 300, 48)),
        ("Back-wheel", _circle(505, 300, 48)),
        ("Mirror", [(205, 165), (232, 168), (230, 188), (208, 186)]),
    ],
    damages=[
        ("Dent", _circle(262, 245, 30)),
        ("Scratch", [(345, 262), (425, 232), (429, 241), (349, 272)]),
        ("Broken part", [(45, 250), (78, 240), (78, 285), (62, 270), (47, 288)]),
    ],
)

FRONT = Example(
    name="Пример 2: вид спереди (рисунок)",
    parts=[
        ("Roof", [(210, 75), (430, 75), (445, 98), (195, 98)]),
        ("Windshield", [(195, 98), (445, 98), (490, 180), (150, 180)]),
        ("Hood", [(150, 180), (490, 180), (525, 235), (115, 235)]),
        ("Front-bumper", [(105, 235), (535, 235), (530, 325), (110, 325)]),
        ("Headlight", [(128, 245), (205, 248), (198, 275), (130, 272)]),
        ("Headlight", [(512, 245), (435, 248), (442, 275), (510, 272)]),
        ("Grille", _rect(230, 245, 410, 275)),
        ("License-plate", _rect(275, 288, 365, 312)),
        ("Mirror", [(105, 160), (145, 165), (142, 188), (108, 184)]),
        ("Mirror", [(535, 160), (495, 165), (498, 188), (532, 184)]),
    ],
    damages=[
        ("Cracked", [(250, 115), (262, 112), (300, 140), (345, 170), (335, 174), (290, 145)]),
        ("Paint chip", _circle(390, 205, 13)),
        ("Broken part", [(448, 250), (500, 247), (495, 272), (470, 260), (450, 270)]),
    ],
)

EXAMPLES = [SIDE, FRONT]

_PART_INDEX = {part.title: index for index, part in PARTS_BY_INDEX.items()}
_DAMAGE_INDEX = {damage.title: index for index, damage in DAMAGES_BY_INDEX.items()}

_PART_FILL = {
    "Front-window": (181, 208, 224),
    "Back-window": (181, 208, 224),
    "Windshield": (181, 208, 224),
    "Front-wheel": (62, 66, 72),
    "Back-wheel": (62, 66, 72),
    "Headlight": (244, 232, 170),
    "Grille": (110, 116, 126),
    "License-plate": (250, 250, 250),
}
_BODY_FILL = (150, 172, 196)


def _fill(mask: np.ndarray, polygon: Polygon, value: int) -> None:
    cv2.fillPoly(mask, [np.array(polygon, dtype=np.int32)], value)


def build_masks(example: Example) -> tuple[np.ndarray, np.ndarray]:
    """Маска деталей [H, W] и «вероятности» повреждений [C, H, W] из разметки."""
    part_mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    for title, polygon in example.parts:
        _fill(part_mask, polygon, _PART_INDEX[title])

    damage_probs = np.zeros((DAMAGE_CLASSES, HEIGHT, WIDTH), dtype=np.uint8)
    for title, polygon in example.damages:
        _fill(damage_probs[_DAMAGE_INDEX[title]], polygon, 1)
    return part_mask, damage_probs


def render(example: Example) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), (232, 235, 239))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 322, WIDTH, HEIGHT], fill=(205, 209, 215))
    for title, polygon in example.parts:
        draw.polygon(polygon, fill=_PART_FILL.get(title, _BODY_FILL), outline=(40, 48, 60))
    for _, polygon in example.damages:
        draw.polygon(polygon, fill=(92, 62, 58), outline=(30, 20, 20))
    draw.text((16, 14), "SYNTHETIC EXAMPLE - HAND LABELED, NOT MODEL OUTPUT", fill=(60, 66, 76))
    return image


def to_data_url(image: Image.Image) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
