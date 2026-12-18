"""Проверка целостности файлов игры по манифесту SHA-256 с сервера."""
import hashlib
from pathlib import Path

from .remote import MANIFEST_URL, fetch_json


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(game_dir: str) -> list[str]:
    """Список повреждённых или отсутствующих файлов из манифеста."""
    broken: list[str] = []
    try:
        manifest = fetch_json(MANIFEST_URL)
    except Exception:
        return broken  # нет связи — не блокируем запуск
    for rel, expected in manifest.get("files", {}).items():
        path = Path(game_dir) / rel
        if not path.is_file() or _sha256(path) != expected:
            broken.append(rel)
    return broken
