"""Запуск Minecraft: сборка команды по version.json (Fabric/vanilla)."""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import uuid as uuidlib
import zipfile
from pathlib import Path

from robworld import config
from robworld.core.paths import game_dir as default_game_dir
from robworld.core import logging as core_log
from robworld.services.account import offline_uuid


class LauncherError(Exception):
    pass


def find_java() -> str:
    java = shutil.which("java")
    if java:
        return java
    # типовые расположения, поставляемые с Minecraft Launcher
    candidates = [
        Path(os.environ.get("PROGRAMFILES", "C:\\Program Files"))
        / "Eclipse Adoptium",
        Path(os.environ.get("PROGRAMFILES", "C:\\Program Files")) / "Java",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Packages"
        / "Microsoft.4297144709820_8wekyb3d8bbwe"
        / "LocalCache" / "Local" / "Packages" / ".." / "runtime",
    ]
    for base in candidates:
        if base.exists():
            for exe in base.rglob("javaw.exe"):
                return str(exe)
    raise LauncherError("Java не найдена. Установите JDK 17+ или укажите путь в PATH.")


def resolve_library(lib: dict) -> dict | None:
    rules = lib.get("rules")
    if rules:
        allowed = False
        for r in rules:
            os_name = r.get("os", {}).get("name")
            match = os_name is None or os_name == "windows"
            action = r.get("action") == "allow"
            if match and action:
                allowed = True
            elif match and not action:
                allowed = False
        if not allowed:
            return None
    d = lib.get("downloads", {}).get("artifact")
    return d


def extract_natives(vdir: Path, libs: list[dict]) -> Path:
    ndir = vdir / "natives"
    ndir.mkdir(exist_ok=True)
    for lib in libs:
        d = lib.get("downloads", {})
        for key, item in d.items():
            if key.startswith("natives-") and "windows" in key:
                jar = vdir.parent / item["path"]
                if jar.exists():
                    with zipfile.ZipFile(jar) as z:
                        for name in z.namelist():
                            if name.endswith((".dll",)):
                                (ndir / Path(name).name).write_bytes(z.read(name))
    return ndir


def launch(settings, log=print) -> subprocess.Popen:
    gdir = Path(settings.game_dir()) if settings.game_dir() else default_game_dir()
    versions_dir = gdir / "versions"

    # ищем профиль Fabric (последний по имени)
    candidates = sorted(p for p in versions_dir.glob("*-fabric-*.json")) \
        if versions_dir.exists() else []
    if not candidates:
        raise LauncherError(
            f"Fabric-профиль не найден в {versions_dir}. "
            "Запустите лаунчер ещё раз — клиент установится автоматически.")
    version_json = candidates[-1]
    version_id = version_json.stem
    vdir = version_json.parent

    data = json.loads(version_json.read_text(encoding="utf-8"))
    libs = [l for l in data.get("libraries", []) if resolve_library(l)]

    # докачиваем отсутствующие библиотеки
    lib_dir = gdir / "libraries"
    for lib in libs:
        d = resolve_library(lib)
        if not d:
            continue
        dest = lib_dir / d["path"]
        if not dest.exists():
            log(f"библиотека: {d['path']}")
            import urllib.request
            dest.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(d["url"], headers={"User-Agent": config.APP_NAME})
            with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
                f.write(r.read())

    client_jar = vdir / f"{version_id}.jar"
    classpath = os.pathsep.join(
        [str(lib_dir / resolve_library(l)["path"]) for l in libs if resolve_library(l)]
        + ([str(client_jar)] if client_jar.exists() else []))

    natives = extract_natives(vdir, libs)

    nick = settings.nickname()
    uid = offline_uuid(nick)

    assets_root = gdir / "assets"
    asset_index = data.get("assetIndex", {})
    index_id = asset_index.get("id", "legacy")
    index_path = assets_root / "indexes" / f"{index_id}.json"
    if asset_index and not index_path.exists():
        log("загрузка индекса ресурсов…")
        index_path.parent.mkdir(parents=True, exist_ok=True)
        import urllib.request
        req = urllib.request.Request(asset_index["url"],
                                     headers={"User-Agent": config.APP_NAME})
        with urllib.request.urlopen(req, timeout=30) as r:
            index_path.write_bytes(r.read())
        # докачиваем недостающие объекты (только отсутствующие)
        objects = json.loads(index_path.read_text(encoding="utf-8")).get("objects", {})
        for k, obj in objects.items():
            opath = assets_root / "objects" / obj["hash"][:2] / obj["hash"]
            if not opath.exists():
                opath.parent.mkdir(parents=True, exist_ok=True)
                url = f"https://resources.download.minecraft.net/{obj['hash'][:2]}/{obj['hash']}"
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": config.APP_NAME})
                    with urllib.request.urlopen(req, timeout=30) as r, open(opath, "wb") as f:
                        f.write(r.read())
                except OSError:
                    pass

    def rep(s: str) -> str:
        return (s.replace("${auth_player_name}", nick)
                 .replace("${version_name}", version_id)
                 .replace("${game_directory}", str(gdir))
                 .replace("${assets_root}", str(assets_root))
                 .replace("${assetIndex_id}", index_id)
                 .replace("${assets_index_name}", index_id)
                 .replace("${auth_uuid}", uid)
                 .replace("${auth_access_token}", "0")
                 .replace("${user_type}", "msa")
                 .replace("${version_type}", data.get("type", "release"))
                 .replace("${natives_directory}", str(natives))
                 .replace("${launcher_name}", config.APP_NAME.replace(" ", ""))
                 .replace("${launcher_version}", config.APP_VERSION)
                 .replace("${classpath}", classpath)
                 .replace("${classpath_separator}", os.pathsep)
                 .replace("${library_directory}", str(lib_dir))
                 .replace("${user_properties}", "{}")
                 .replace("${resolution_width}", "1280")
                 .replace("${resolution_height}", "720"))

    jvm = [a for a in data.get("arguments", {}).get("jvm", []) if isinstance(a, str)]
    game_args = [a for a in data.get("arguments", {}).get("game", [])
                 if isinstance(a, str)]
    if not jvm and data.get("minecraftArguments"):
        game_args = data["minecraftArguments"].split(" ")

    cmd = [find_java(),
           f"-Xmx{settings.ram_gb()}G", f"-Xms{min(2, settings.ram_gb())}G",
           f"-Djava.library.path={natives}",
           "-XX:+UseG1GC", "-Dfile.encoding=UTF-8"]
    cmd += [rep(a) for a in jvm if not a.startswith(("-Xmx", "-Xms"))]
    cmd += ["-cp", classpath, data["mainClass"]]
    cmd += [rep(a) for a in game_args]

    log(f"запуск: {version_id}, {settings.ram_gb()} ГБ, игрок {nick}")
    core_log.append(f"minecraft: {' '.join(cmd[:6])}…")
    return subprocess.Popen(cmd, cwd=str(gdir),
                            creationflags=subprocess.CREATE_NO_WINDOW)


def launch_in_thread(parent_widget, settings, on_log, on_error) -> None:
    from PyQt6.QtCore import QThread, pyqtSignal

    class _Worker(QThread):
        log = pyqtSignal(str)
        error = pyqtSignal(str)
        started_ok = pyqtSignal()

        def run(self_inner) -> None:
            try:
                launch(settings, self_inner.log.emit)
                self_inner.started_ok.emit()
            except LauncherError as e:
                self_inner.error.emit(str(e))
            except Exception as e:  # noqa: BLE001
                self_inner.error.emit(f"{type(e).__name__}: {e}")

    w = _Worker(parent_widget)
    w.log.connect(on_log)
    w.error.connect(on_error)
    w.start()
    if not hasattr(parent_widget, "_workers"):
        parent_widget._workers = []
    parent_widget._workers.append(w)
