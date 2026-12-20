"""Установка/настройка Fabric-клиента: профиль версии и библиотеки."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld import config
from robworld.core.paths import game_dir
from robworld.core import logging as core_log

META = "https://meta.fabricmc.net/v2"
UA = {"User-Agent": f"{config.APP_NAME}/{config.APP_VERSION}"}


def http_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def http_download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
        while True:
            buf = r.read(1024 * 256)
            if not buf:
                break
            f.write(buf)


def latest_loader_version() -> str:
    loaders = http_json(f"{META}/versions/loader")
    for item in loaders:
        if item.get("stable"):
            return item["version"]
    return loaders[0]["version"]


def ensure_fabric(game: Path, mc_version: str) -> str:
    """Гарантирует профиль Fabric в versions/. Возвращает имя версии."""
    core_log.append(f"fabric: game_dir={game} (существует: {game.exists()})")
    core_log.append(f"fabric: запрашиваю версии loader у {META}")
    loader = latest_loader_version()
    core_log.append(f"fabric: loader={loader}")
    version_name = f"{mc_version}-fabric-{loader}"
    vdir = game / "versions" / version_name
    vdir.mkdir(parents=True, exist_ok=True)
    profile_path = vdir / f"{version_name}.json"

    if not profile_path.exists():
        core_log.append(f"fabric: качаю профиль {mc_version}/{loader}")
        profile = http_json(f"{META}/versions/loader/{mc_version}/{loader}/profile/json")
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        core_log.append(f"fabric: создан профиль {version_name}")

    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    lib_dir = game / "libraries"
    libs = profile.get("libraries", [])
    core_log.append(f"fabric: библиотек в профиле: {len(libs)}")
    for i, lib in enumerate(libs, 1):
        d = lib.get("downloads", {}).get("artifact")
        if not d:
            continue
        dest = lib_dir / d["path"]
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            core_log.append(f"fabric: [{i}/{len(libs)}] качаю {d['path']}")
            http_download(d["url"], dest)
    core_log.append(f"fabric: готово — {version_name}")
    return version_name



class FabricWorker(QThread):
    done = pyqtSignal(str)      # имя версии
    error = pyqtSignal(str)

    def __init__(self, settings) -> None:
        super().__init__()
        self.settings = settings

    def run(self) -> None:
        try:
            game = Path(self.settings.game_dir()) if self.settings.game_dir() else game_dir()
            name = ensure_fabric(game, config.DEFAULT_MC_VERSION)
            self.done.emit(name)
        except Exception as e:  # noqa: BLE001
            self.error.emit(f"{type(e).__name__}: {e}")

