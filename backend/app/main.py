import io
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps

from app import demo
from app.catalog import DAMAGES_BY_INDEX, PARTS_BY_INDEX
from app.config import Settings, load_settings
from app.schemas.response import AnalyzeResponse, PhotoResult, StatusResponse
from app.utils.analysis import analyze_masks, summarize

logger = logging.getLogger("uvicorn.error")


def load_engine(settings: Settings):
    """Возвращает (движок, список причин, почему инференс недоступен)."""
    problems = []
    if not settings.part_model_path.is_file():
        problems.append("Не найден файл весов модели деталей (PART_MODEL_PATH).")
    if not settings.damage_model_path.is_file():
        problems.append("Не найден файл весов модели повреждений (DAMAGE_MODEL_PATH).")
    if problems:
        return None, problems

    try:
        from app.utils.inference import SegmentationEngine

        engine = SegmentationEngine(
            settings.part_model_path, settings.damage_model_path, settings.device
        )
    except ImportError:
        logger.exception("Нет зависимостей для инференса")
        return None, ["Не установлены зависимости из requirements-model.txt."]
    except Exception:
        logger.exception("Не удалось загрузить модели")
        return None, ["Файлы весов найдены, но модели не загрузились (подробности в логе)."]
    return engine, []


def create_app(settings: Settings | None = None, engine=None) -> FastAPI:
    settings = settings or load_settings()
    problems: list[str] = []
    if engine is None:
        engine, problems = load_engine(settings)
    if engine is None:
        logger.warning("Демо-режим: %s", " ".join(problems))

    app = FastAPI(title="Проверка автомобилей")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allow_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/api/status", response_model=StatusResponse)
    def status():
        return StatusResponse(
            mode="model" if engine else "demo",
            problems=problems,
            maxFiles=settings.max_files,
            maxFileMb=settings.max_file_mb,
        )

    @app.get("/api/meta")
    def meta():
        return {
            "parts": [
                {"id": part.id, "label": part.label, "zones": list(part.zones)}
                for part in PARTS_BY_INDEX.values()
            ],
            "damages": [
                {"id": damage.id, "label": damage.label} for damage in DAMAGES_BY_INDEX.values()
            ],
        }

    @app.get("/api/demo", response_model=AnalyzeResponse)
    def demo_example():
        photos, analyses = [], []
        for example in demo.EXAMPLES:
            analysis = analyze_masks(*demo.build_masks(example))
            analyses.append(analysis)
            photos.append(
                PhotoResult(
                    name=example.name,
                    findings=analysis.findings,
                    image=demo.to_data_url(demo.render(example)),
                )
            )
        parts, final_score = summarize(analyses)
        return AnalyzeResponse(
            source="hand_labeled_example", photos=photos, parts=parts, finalScore=final_score
        )

    # Обычная (не async) функция: инференс занимает CPU и выполняется в пуле потоков.
    @app.post("/api/analyze", response_model=AnalyzeResponse)
    def analyze(files: list[UploadFile] = File(...)):
        if engine is None:
            raise HTTPException(
                503,
                "Анализ своих фотографий недоступен: модели не загружены. " + " ".join(problems),
            )
        if len(files) > settings.max_files:
            raise HTTPException(413, f"Можно загрузить не больше {settings.max_files} фото.")

        # Сначала проверяются все файлы, чтобы не тратить инференс впустую.
        images = [_read_image(file, settings.max_file_mb) for file in files]

        photos, analyses = [], []
        for file, image in zip(files, images, strict=True):
            analysis = analyze_masks(*engine.predict(image))
            analyses.append(analysis)
            photos.append(PhotoResult(name=file.filename or "photo", findings=analysis.findings))
        parts, final_score = summarize(analyses)
        return AnalyzeResponse(source="model", photos=photos, parts=parts, finalScore=final_score)

    # Собранный фронтенд, если он есть: приложение работает с одного адреса.
    if settings.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="frontend")

    return app


def _read_image(file: UploadFile, max_mb: int) -> Image.Image:
    limit = max_mb * 1024 * 1024
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, f"Файл {file.filename} больше {max_mb} МБ.")
    try:
        image = Image.open(io.BytesIO(content))
        # Поворот по EXIF, чтобы рамки совпадали с тем, что показывает браузер.
        return ImageOps.exif_transpose(image).convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(400, f"Файл {file.filename} не является изображением.") from error


def __getattr__(name: str):
    # `uvicorn app.main:app` создаёт приложение при первом обращении,
    # а импорт модуля в тестах не читает окружение и не загружает модели.
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
