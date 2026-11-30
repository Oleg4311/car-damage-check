"""Инференс двух сегментационных моделей MAnet (детали и повреждения).

Требует зависимостей из requirements-model.txt и файлов весов, которых нет в
репозитории. Импортируется только тогда, когда оба файла найдены.
"""

from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from segmentation_models_pytorch import MAnet
from torchvision import transforms as T

from app.catalog import DAMAGE_CLASSES, PART_CLASSES

INPUT_SIZE = (320, 320)

preprocess = T.Compose(
    [
        T.Resize(INPUT_SIZE),
        T.ToTensor(),
        T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


def load_model(path: Path, num_classes: int, device: torch.device) -> torch.nn.Module:
    # weights_only=True не даёт файлу весов выполнить произвольный код.
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    # Веса энкодера берутся из чекпойнта, скачивать ImageNet не нужно.
    model = MAnet(classes=num_classes, encoder_weights=None)
    model.load_state_dict(checkpoint["model_state_dict"])
    return model.to(device).eval()


class SegmentationEngine:
    def __init__(self, part_path: Path, damage_path: Path, device: str | None = None):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.part_model = load_model(part_path, PART_CLASSES, self.device)
        self.damage_model = load_model(damage_path, DAMAGE_CLASSES, self.device)

    def predict(self, image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
        """Возвращает маску деталей [H, W] и вероятности повреждений [C, H, W]."""
        tensor = preprocess(image.convert("RGB")).unsqueeze(0).to(self.device)
        with torch.no_grad():
            part_mask = self.part_model(tensor).argmax(dim=1)[0]
            damage_probs = F.softmax(self.damage_model(tensor), dim=1)[0]
        return part_mask.cpu().numpy(), damage_probs.cpu().numpy()
