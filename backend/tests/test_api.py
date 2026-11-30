"""HTTP API без настоящих моделей: вместо них поддельный движок."""

import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.catalog import DAMAGE_CLASSES
from app.config import Settings
from app.main import create_app


class FakeEngine:
    """Всегда «находит» вмятину на капоте; запоминает размеры фотографий."""

    def __init__(self):
        self.sizes = []

    def predict(self, image):
        self.sizes.append(image.size)
        parts = np.full((100, 100), 14, dtype=np.uint8)  # капот
        damage = np.zeros((DAMAGE_CLASSES, 100, 100), dtype=np.float32)
        damage[5, 0:50, 0:40] = 1  # вмятина
        return parts, damage


@pytest.fixture
def settings(tmp_path):
    return Settings(
        part_model_path=tmp_path / "parts.pth",
        damage_model_path=tmp_path / "damages.pth",
        device="cpu",
        allow_origins=["http://localhost:5173"],
        frontend_dist=tmp_path / "dist",
        max_files=2,
        max_file_mb=1,
    )


def photo(name="car.png", size=(40, 20), exif_orientation=None):
    buffer = io.BytesIO()
    image = Image.new("RGB", size, "gray")
    if exif_orientation:
        exif = Image.Exif()
        exif[0x0112] = exif_orientation
        image.save(buffer, format="JPEG", exif=exif)
    else:
        image.save(buffer, format="PNG")
    return ("files", (name, buffer.getvalue(), "image/png"))


def test_without_weights_app_runs_in_demo_mode(settings):
    client = TestClient(create_app(settings))

    status = client.get("/api/status").json()
    assert status["mode"] == "demo"
    assert len(status["problems"]) == 2
    # Пути на сервере наружу не отдаются.
    assert str(settings.part_model_path.parent) not in " ".join(status["problems"])


def test_demo_mode_refuses_to_analyze_user_photos(settings):
    response = TestClient(create_app(settings)).post("/api/analyze", files=[photo()])

    assert response.status_code == 503
    assert "модели не загружены" in response.json()["detail"]


def test_broken_weights_do_not_crash_the_app(settings):
    settings.part_model_path.write_bytes(b"not a checkpoint")
    settings.damage_model_path.write_bytes(b"not a checkpoint")

    status = TestClient(create_app(settings)).get("/api/status").json()

    assert status["mode"] == "demo"
    assert status["problems"]


def test_demo_example_is_labeled_and_goes_through_postprocessing(settings):
    body = TestClient(create_app(settings)).get("/api/demo").json()

    assert body["source"] == "hand_labeled_example"
    assert len(body["photos"]) == 2
    assert all(p["image"].startswith("data:image/png;base64,") for p in body["photos"])
    found = {(f["partId"], f["damageId"]) for p in body["photos"] for f in p["findings"]}
    assert found == {
        ("front_door", "dent"),
        ("back_door", "scratch"),
        ("front_bumper", "broken_part"),
        ("windshield", "cracked"),
        ("hood", "paint_chip"),
        ("headlight", "broken_part"),
    }


def test_all_uploaded_photos_are_analyzed(settings):
    engine = FakeEngine()
    client = TestClient(create_app(settings, engine=engine))

    response = client.post("/api/analyze", files=[photo("a.png"), photo("b.png", (30, 30))])

    body = response.json()
    assert response.status_code == 200
    assert body["source"] == "model"
    assert [p["name"] for p in body["photos"]] == ["a.png", "b.png"]
    assert engine.sizes == [(40, 20), (30, 30)]
    assert body["finalScore"] == 1.0
    assert client.get("/api/status").json()["mode"] == "model"


def test_exif_rotation_is_applied(settings):
    engine = FakeEngine()
    client = TestClient(create_app(settings, engine=engine))

    client.post("/api/analyze", files=[photo("r.jpg", (40, 20), exif_orientation=6)])

    assert engine.sizes == [(20, 40)]


def test_non_image_is_rejected_before_inference(settings):
    engine = FakeEngine()
    client = TestClient(create_app(settings, engine=engine))
    bad = ("files", ("note.txt", b"hello", "text/plain"))

    response = client.post("/api/analyze", files=[photo(), bad])

    assert response.status_code == 400
    assert engine.sizes == []


def test_upload_limits(settings):
    client = TestClient(create_app(settings, engine=FakeEngine()))
    big = ("files", ("big.png", b"0" * (1024 * 1024 + 1), "image/png"))

    assert client.post("/api/analyze", files=[big]).status_code == 413
    assert client.post("/api/analyze", files=[photo()] * 3).status_code == 413
    assert client.post("/api/analyze").status_code == 422


def test_built_frontend_is_served_next_to_api(settings):
    settings.frontend_dist.mkdir()
    (settings.frontend_dist / "index.html").write_text("<h1>front</h1>", encoding="utf-8")
    client = TestClient(create_app(settings))

    assert "front" in client.get("/").text
    assert client.get("/api/status").status_code == 200


def test_meta_lists_all_classes(settings):
    meta = TestClient(create_app(settings)).get("/api/meta").json()

    assert len(meta["parts"]) == 21
    assert len(meta["damages"]) == 8
