"""Запуск без Docker: ставит зависимости, собирает фронтенд и поднимает сервер.

python scripts/run.py            демо-режим
python scripts/run.py --model    дополнительно поставить torch для инференса
"""

import argparse
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"


def run(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    subprocess.run(command, cwd=cwd, env=env, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8140)
    parser.add_argument("--model", action="store_true", help="поставить зависимости инференса")
    args = parser.parse_args()

    npm = shutil.which("npm")
    if not npm:
        sys.exit("Не найден npm: установите Node.js 22 или новее.")

    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        venv.create(VENV, with_pip=True)
    requirements = "requirements-model.txt" if args.model else "requirements.txt"
    run([str(python), "-m", "pip", "install", "-q", "-r", requirements], BACKEND)

    run([npm, "ci", "--no-audit", "--no-fund"], FRONTEND)
    # Пустой адрес API перекрывает возможный локальный frontend/.env.
    run([npm, "run", "build"], FRONTEND, {**os.environ, "VITE_API_URL": ""})

    print(f"\nОткройте http://127.0.0.1:{args.port}\n", flush=True)
    try:
        run([str(python), "-m", "uvicorn", "app.main:app", "--port", str(args.port)], BACKEND)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
