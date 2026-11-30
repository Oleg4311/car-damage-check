"""Постобработка масок: связывает найденные повреждения с деталями.

Модуль не зависит от torch: на вход идут массивы numpy, поэтому один и тот же
код используется для ответа моделей и для примера с ручной разметкой.
"""

from dataclasses import dataclass

import cv2
import numpy as np

from app.catalog import DAMAGES_BY_INDEX, PARTS_BY_INDEX
from app.schemas.response import BBox, Finding, PartSummary

DAMAGE_THRESHOLD = 0.5
MIN_BOX_SIDE = 5
# Деталь считается видимой, если занимает не меньше этой доли кадра.
MIN_VISIBLE_SHARE = 0.005
MAX_SCORE = 5

STATUS_DAMAGED = "Бита"
STATUS_INTACT = "Не бита"
STATUS_UNSEEN = "Не видно"


@dataclass
class PhotoAnalysis:
    findings: list[Finding]
    visible_parts: set[int]


def analyze_masks(part_mask: np.ndarray, damage_probs: np.ndarray) -> PhotoAnalysis:
    """Разбирает результат сегментации одной фотографии.

    part_mask: [H, W], номер класса детали в каждом пикселе (0 - фон).
    damage_probs: [C, H, W], вероятности классов повреждений (канал 0 - фон).
    """
    if damage_probs.shape[1:] != part_mask.shape:
        raise ValueError("Размеры масок деталей и повреждений не совпадают")

    height, width = part_mask.shape
    findings: list[Finding] = []

    for damage_index, damage in DAMAGES_BY_INDEX.items():
        binary = (damage_probs[damage_index] > DAMAGE_THRESHOLD).astype(np.uint8)
        if not binary.any():
            continue

        count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
        for component in range(1, count):
            x, y, w, h = (int(value) for value in stats[component, :4])
            if w < MIN_BOX_SIDE or h < MIN_BOX_SIDE:
                continue

            region = labels == component
            part_ids, pixels = np.unique(part_mask[region], return_counts=True)
            part_index = int(part_ids[np.argmax(pixels)])
            part = PARTS_BY_INDEX.get(part_index)
            if part is None:  # область в основном лежит на фоне
                continue

            part_region = part_mask == part_index
            union = np.logical_or(region, part_region).sum()
            iou = np.logical_and(region, part_region).sum() / union

            findings.append(
                Finding(
                    partId=part.id,
                    partLabel=part.label,
                    damageId=damage.id,
                    damageLabel=damage.label,
                    score=round(float(iou) * MAX_SCORE, 2),
                    box=BBox(x=x / width, y=y / height, width=w / width, height=h / height),
                )
            )

    part_ids, pixels = np.unique(part_mask, return_counts=True)
    visible = {
        int(index)
        for index, amount in zip(part_ids, pixels, strict=True)
        if int(index) in PARTS_BY_INDEX and amount / part_mask.size >= MIN_VISIBLE_SHARE
    }
    return PhotoAnalysis(findings=findings, visible_parts=visible)


def summarize(photos: list[PhotoAnalysis]) -> tuple[list[PartSummary], float | None]:
    """Сводит результаты по всем фотографиям в таблицу деталей и общий балл."""
    findings = [finding for photo in photos for finding in photo.findings]
    visible = set().union(*(photo.visible_parts for photo in photos)) if photos else set()

    summaries = []
    for index, part in PARTS_BY_INDEX.items():
        own = [finding for finding in findings if finding.partId == part.id]
        if own:
            status, score = STATUS_DAMAGED, max(finding.score for finding in own)
        elif index in visible:
            status, score = STATUS_INTACT, 0.0
        else:
            status, score = STATUS_UNSEEN, None
        summaries.append(
            PartSummary(
                id=part.id,
                label=part.label,
                status=status,
                score=score,
                damages=sorted({finding.damageLabel for finding in own}),
                zones=list(part.zones),
            )
        )

    if findings:
        final_score = round(sum(finding.score for finding in findings) / len(findings), 2)
    else:
        final_score = 0.0 if visible else None
    return summaries, final_score
