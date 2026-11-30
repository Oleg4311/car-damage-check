"""Проверка кода инференса со случайно инициализированными сетями.

Запускается только при установленных зависимостях из requirements-model.txt.
Файлы весов не читаются: torch.load подменён. Качество моделей не проверяется.
"""

import pytest

torch = pytest.importorskip("torch")
smp = pytest.importorskip("segmentation_models_pytorch")

from PIL import Image  # noqa: E402

from app.catalog import DAMAGE_CLASSES, PART_CLASSES  # noqa: E402
from app.utils import inference  # noqa: E402
from app.utils.analysis import analyze_masks, summarize  # noqa: E402


def test_engine_loads_state_dicts_and_produces_masks(monkeypatch, tmp_path):
    torch.manual_seed(0)
    calls = []

    def fake_load(path, map_location, weights_only):
        calls.append(weights_only)
        classes = PART_CLASSES if path.name == "parts.pth" else DAMAGE_CLASSES
        model = smp.MAnet(classes=classes, encoder_weights=None)
        return {"model_state_dict": model.state_dict()}

    monkeypatch.setattr(inference.torch, "load", fake_load)
    engine = inference.SegmentationEngine(tmp_path / "parts.pth", tmp_path / "damages.pth", "cpu")

    parts, damage = engine.predict(Image.new("RGBA", (64, 48), "gray"))

    assert calls == [True, True]
    assert parts.shape == (320, 320)
    assert damage.shape == (DAMAGE_CLASSES, 320, 320)
    assert parts.max() < PART_CLASSES
    assert damage.sum(axis=0) == pytest.approx(1.0, abs=1e-5)
    summarize([analyze_masks(parts, damage)])
