"""Классы моделей: порядок берётся из JSON-файлов разметки в app/static.

Индекс класса в маске равен позиции в JSON плюс один, ноль означает фон.
"""

import json
from dataclasses import dataclass
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

# Название класса в разметке -> (id, подпись, зоны на схеме вида сверху).
# Модель не различает левую и правую стороны, поэтому у парных деталей
# указаны обе зоны. Пустой список: детали нет на схеме, она есть только в таблице.
PARTS = {
    "Quarter-panel": ("quarter_panel", "Заднее крыло", ["left_fender_rear", "right_fender_rear"]),
    "Front-wheel": ("front_wheel", "Переднее колесо", []),
    "Back-window": ("back_window", "Заднее боковое окно", []),
    "Trunk": ("trunk", "Крышка багажника", []),
    "Front-door": ("front_door", "Передняя дверь", ["left_door_front", "right_door_front"]),
    "Rocker-panel": ("rocker_panel", "Порог", []),
    "Grille": ("grille", "Решётка радиатора", []),
    "Windshield": ("windshield", "Лобовое стекло", ["windshield"]),
    "Front-window": ("front_window", "Переднее боковое окно", []),
    "Back-door": ("back_door", "Задняя дверь", ["left_door_rear", "right_door_rear"]),
    "Headlight": ("headlight", "Фара", ["left_headlight", "right_headlight"]),
    "Back-wheel": ("back_wheel", "Заднее колесо", []),
    "Back-windshield": ("rear_window", "Заднее стекло", ["rear_window"]),
    "Hood": ("hood", "Капот", ["hood"]),
    "Fender": ("fender", "Переднее крыло", ["left_fender_front", "right_fender_front"]),
    "Tail-light": ("tail_light", "Задний фонарь", []),
    "License-plate": ("license_plate", "Номерной знак", []),
    "Front-bumper": ("front_bumper", "Передний бампер", ["front_bumper"]),
    "Back-bumper": ("rear_bumper", "Задний бампер", ["rear_bumper"]),
    "Mirror": ("mirror", "Зеркало", ["left_mirror", "right_mirror"]),
    "Roof": ("roof", "Крыша", ["roof"]),
}

DAMAGES = {
    "Missing part": ("missing_part", "Отсутствует деталь"),
    "Broken part": ("broken_part", "Деталь сломана"),
    "Scratch": ("scratch", "Царапина"),
    "Cracked": ("cracked", "Трещина"),
    "Dent": ("dent", "Вмятина"),
    "Flaking": ("flaking", "Отслоение краски"),
    "Paint chip": ("paint_chip", "Скол краски"),
    "Corrosion": ("corrosion", "Коррозия"),
}


@dataclass(frozen=True)
class Part:
    class_index: int
    title: str
    id: str
    label: str
    zones: tuple[str, ...]


@dataclass(frozen=True)
class Damage:
    class_index: int
    title: str
    id: str
    label: str


def _titles(filename: str) -> list[str]:
    with open(STATIC_DIR / filename, encoding="utf-8") as file:
        return [item["title"] for item in json.load(file)["classes"]]


def load_parts() -> dict[int, Part]:
    result = {}
    for index, title in enumerate(_titles("car_parts_meta.json"), start=1):
        part_id, label, zones = PARTS[title]
        result[index] = Part(index, title, part_id, label, tuple(zones))
    return result


def load_damages() -> dict[int, Damage]:
    result = {}
    for index, title in enumerate(_titles("car_damage_meta.json"), start=1):
        damage_id, label = DAMAGES[title]
        result[index] = Damage(index, title, damage_id, label)
    return result


PARTS_BY_INDEX = load_parts()
DAMAGES_BY_INDEX = load_damages()

# Число выходных каналов моделей: классы разметки плюс фон.
PART_CLASSES = len(PARTS_BY_INDEX) + 1
DAMAGE_CLASSES = len(DAMAGES_BY_INDEX) + 1
