"""Постобработка масок на маленьких синтетических массивах."""

import numpy as np
import pytest

from app.catalog import DAMAGE_CLASSES, DAMAGES_BY_INDEX, PARTS_BY_INDEX
from app.utils.analysis import analyze_masks, summarize

PART = {part.title: index for index, part in PARTS_BY_INDEX.items()}
DAMAGE = {damage.title: index for index, damage in DAMAGES_BY_INDEX.items()}


def blank(height=100, width=200):
    return (
        np.zeros((height, width), dtype=np.uint8),
        np.zeros((DAMAGE_CLASSES, height, width), dtype=np.float32),
    )


def test_class_order_matches_annotation_files():
    assert len(PARTS_BY_INDEX) == 21
    assert len(DAMAGES_BY_INDEX) == 8
    assert PARTS_BY_INDEX[1].title == "Quarter-panel"
    assert PARTS_BY_INDEX[14].id == "hood"
    assert DAMAGES_BY_INDEX[3].title == "Scratch"


def test_damage_is_assigned_to_part_with_score_and_normalized_box():
    parts, damage = blank()
    parts[0:50, 0:100] = PART["Hood"]  # 5000 пикселей
    damage[DAMAGE["Dent"], 10:30, 20:70] = 0.9  # 1000 пикселей внутри капота

    [finding] = analyze_masks(parts, damage).findings

    assert (finding.partId, finding.damageId) == ("hood", "dent")
    assert finding.damageLabel == "Вмятина"
    assert finding.score == 1.0  # IoU 0.2, умноженный на 5
    assert finding.box.model_dump() == {"x": 0.1, "y": 0.1, "width": 0.25, "height": 0.2}


def test_dominant_part_wins():
    parts, damage = blank()
    parts[:, :100] = PART["Front-door"]
    parts[:, 100:] = PART["Back-door"]
    damage[DAMAGE["Scratch"], 10:30, 90:130] = 1  # 10 столбцов слева, 30 справа

    [finding] = analyze_masks(parts, damage).findings

    assert finding.partId == "back_door"


def test_background_damage_channel_is_ignored():
    parts, damage = blank()
    parts[:] = PART["Hood"]
    damage[0] = 1  # «нет повреждения» почти на всём кадре

    assert analyze_masks(parts, damage).findings == []


@pytest.mark.parametrize(
    "region, found",
    [((10, 14, 10, 40), False), ((10, 40, 10, 14), False), ((10, 15, 10, 15), True)],
)
def test_tiny_regions_are_dropped(region, found):
    parts, damage = blank()
    parts[:] = PART["Hood"]
    y0, y1, x0, x1 = region
    damage[DAMAGE["Dent"], y0:y1, x0:x1] = 1

    assert bool(analyze_masks(parts, damage).findings) is found


def test_threshold_is_strict():
    parts, damage = blank()
    parts[:] = PART["Hood"]
    damage[DAMAGE["Dent"], 10:30, 10:30] = 0.5

    assert analyze_masks(parts, damage).findings == []


def test_damage_mostly_on_background_is_skipped():
    parts, damage = blank()
    parts[:, :20] = PART["Hood"]
    damage[DAMAGE["Dent"], 10:30, 10:60] = 1

    assert analyze_masks(parts, damage).findings == []


def test_separate_regions_are_scored_independently():
    parts, damage = blank()
    parts[:50, :100] = PART["Hood"]
    parts[50:, 100:] = PART["Roof"]
    damage[DAMAGE["Dent"], 0:20, 0:50] = 1
    damage[DAMAGE["Dent"], 60:80, 120:170] = 1

    findings = analyze_masks(parts, damage).findings

    # Вторая область того же класса не входит в IoU первой.
    assert [(f.partId, f.score) for f in findings] == [("hood", 1.0), ("roof", 1.0)]


def test_summary_statuses_and_final_score_over_several_photos():
    first_parts, first_damage = blank()
    first_parts[:50, :100] = PART["Hood"]
    first_damage[DAMAGE["Dent"], 0:20, 0:50] = 1  # балл 1.0
    second_parts, second_damage = blank()
    second_parts[:50, :100] = PART["Hood"]
    second_parts[50:, :100] = PART["Roof"]
    second_damage[DAMAGE["Scratch"], 0:20, 0:100] = 1  # балл 2.0

    parts, final = summarize(
        [analyze_masks(first_parts, first_damage), analyze_masks(second_parts, second_damage)]
    )
    by_id = {part.id: part for part in parts}

    assert len(parts) == 21
    assert (by_id["hood"].status, by_id["hood"].score) == ("Бита", 2.0)
    assert by_id["hood"].damages == ["Вмятина", "Царапина"]
    assert (by_id["roof"].status, by_id["roof"].score) == ("Не бита", 0.0)
    assert (by_id["trunk"].status, by_id["trunk"].score) == ("Не видно", None)
    assert final == 1.5


def test_nothing_visible_gives_no_final_score():
    parts, final = summarize([analyze_masks(*blank())])

    assert final is None
    assert {part.status for part in parts} == {"Не видно"}


def test_visible_car_without_damage_scores_zero():
    parts, damage = blank()
    parts[:] = PART["Hood"]

    assert summarize([analyze_masks(parts, damage)])[1] == 0.0


def test_few_stray_pixels_do_not_make_part_visible():
    parts, damage = blank()
    parts[0, :10] = PART["Hood"]  # 0.05% кадра

    assert analyze_masks(parts, damage).visible_parts == set()


def test_mask_size_mismatch_is_rejected():
    parts, _ = blank()
    _, damage = blank(50, 50)

    with pytest.raises(ValueError):
        analyze_masks(parts, damage)
