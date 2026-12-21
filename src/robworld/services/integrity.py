"""Сверка файлов клиента с эталоном (sha256)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld.core.paths import install_dir, resource_path
from robworld.services import client_deploy

MANIFEST_NAME = "client_manifest.json"
CHUNK = 1024 * 1024


def client_root(settings) -> Path:
    if client_deploy.is_installed():
        return client_deploy.client_dir()
    saved = settings.client_dir()
    if saved:
        return Path(saved)
    return install_dir() / "client"


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            buf = f.read(CHUNK)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def build_manifest(root: Path) -> dict:
    manifest = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            manifest[p.relative_to(root).as_posix()] = hash_file(p)
    return manifest


def save_manifest(root: Path) -> Path:
    """Служебная функция: сгенерировать эталон после сборки клиента."""
    out = resource_path(MANIFEST_NAME)
    out.write_text(json.dumps(build_manifest(root), indent=2), encoding="utf-8")
    return out


def check(root: Path, manifest: dict) -> list[str]:
    problems: list[str] = []
    if not root.exists():
        return [f"папка клиента не найдена: {root}"]
    actual = {p.relative_to(root).as_posix()
              for p in root.rglob("*") if p.is_file()}
    expected = set(manifest.keys())
    for rel in sorted(expected - actual):
        problems.append(f"отсутствует: {rel}")
    for rel in sorted(actual - expected):
        problems.append(f"лишний файл: {rel}")
    for rel in sorted(expected & actual):
        if hash_file(root / rel) != manifest[rel]:
            problems.append(f"изменён: {rel}")
    return problems


class IntegrityWorker(QThread):
    result = pyqtSignal(bool, list)  # ok, problems

    def __init__(self, settings) -> None:
        super().__init__()
        self.settings = settings

    def run(self) -> None:
        root = client_root(self.settings)
        mf = resource_path(MANIFEST_NAME)
        if not mf.exists():
            self.result.emit(True, [f"эталон {MANIFEST_NAME} не найден — проверка пропущена"])
            return
        try:
            manifest = json.loads(mf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            self.result.emit(True, [f"эталон повреждён: {e}"])
            return
        problems = check(root, manifest)
        self.result.emit(not problems, problems)
