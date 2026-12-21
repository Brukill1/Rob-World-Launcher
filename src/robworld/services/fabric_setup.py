"""Установка/настройка Fabric-клиента: профиль версии и библиотеки."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld import config
from robworld.core.paths import game_dir
from robworld.core import logging as core_log
from robworld.services import client_deploy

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

def resolve_library(lib: dict) -> dict | None:
    """Путь и URL библиотеки: из downloads.artifact или по Maven-координатам."""
    d = lib.get("downloads", {}).get("artifact")
    if d and d.get("path") and d.get("url"):
        return d
    name = lib.get("name")
    if not name:
        return None
    parts = name.split(":")
    if len(parts) != 3:
        return None
    group, artifact, version = parts
    path = f"{group.replace('.', '/')}/{artifact}/{version}/{artifact}-{version}.jar"
    base = lib.get("url") or "https://libraries.minecraft.net/"
    if not base.endswith("/"):
        base += "/"
    return {"path": path, "url": base + path}

def ensure_fabric(game: Path, mc_version: str) -> str:
    """Гарантирует профиль Fabric в versions/. Возвращает имя версии."""
    core_log.append(f"fabric: game_dir={game} (существует: {game.exists()})")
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
        d = resolve_library(lib)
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
            if client_deploy.is_installed():
                game = client_deploy.client_dir()
            else:
                saved = self.settings.game_dir()
                game = Path(saved) if saved else game_dir()
            name = ensure_fabric(game, config.DEFAULT_MC_VERSION)
            self.done.emit(name)
        except Exception as e:  # noqa: BLE001
            self.error.emit(f"{type(e).__name__}: {e}")

def ensure_fabric_api(mods_dir: Path, mc_version: str) -> None:
    """Качает Fabric API из Modrinth, если его ещё нет в mods."""
    mods_dir.mkdir(parents=True, exist_ok=True)
    for f in mods_dir.glob("fabric-api-*.jar"):
        return  # уже установлен
    try:
        api = http_json(
            "https://api.modrinth.com/v2/project/fabric-api/version"
            f'?game_versions=["{mc_version}"]&loaders=["fabric"]')
    except Exception as e:  # noqa: BLE001
        core_log.append(f"fabric: Fabric API не найден ({e})")
        return
    if not api:
        core_log.append(f"fabric: нет Fabric API для {mc_version}")
        return
    ver = api[0]
    file = ver["files"][0]
    dest = mods_dir / file["filename"]
    core_log.append(f"fabric: качаю Fabric API {file['filename']}")
    http_download(file["url"], dest)
