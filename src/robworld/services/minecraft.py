"""Запуск Minecraft: сборка команды по version.json (Fabric/vanilla)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import subprocess
import threading
import urllib.request
import zipfile
from pathlib import Path

from robworld import config
from robworld.core.paths import game_dir as default_game_dir
from robworld.core import logging as core_log
from robworld.services import client_deploy
from robworld.services.account import offline_uuid
from robworld.services.fabric_setup import ensure_fabric, resolve_library

UA = {"User-Agent": f"{config.APP_NAME}/{config.APP_VERSION}"}
VERSION_MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"


class LauncherError(Exception):
    pass


def find_java() -> str:
    java = shutil.which("java")
    if java:
        return java
    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        / "Eclipse Adoptium",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Java",
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
        / "Minecraft Launcher" / "runtime",
    ]
    for base in candidates:
        if base.exists():
            for exe in base.rglob("javaw.exe"):
                return str(exe)
    raise LauncherError(
        "Java не найдена. Установите JDK 17+ или укажите путь в PATH.")


def _load_version_json(versions_dir: Path, version_id: str) -> dict:
    """Читает version.json, при необходимости докачивая из манифеста Mojang."""
    vdir = versions_dir / version_id
    vdir.mkdir(parents=True, exist_ok=True)
    path = vdir / f"{version_id}.json"
    if not path.exists():
        req = urllib.request.Request(VERSION_MANIFEST, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            manifest = json.loads(r.read().decode("utf-8"))
        url = next((v["url"] for v in manifest["versions"]
                    if v["id"] == version_id), None)
        if not url:
            raise LauncherError(
                f"Версия {version_id} не найдена в манифесте Mojang.")
        _download(url, path)
    return json.loads(path.read_text(encoding="utf-8"))


def extract_natives(vdir: Path, libs: list[dict], lib_dir: Path) -> Path:
    ndir = vdir / "natives"
    ndir.mkdir(exist_ok=True)
    for lib in libs:
        d = lib.get("downloads", {})
        for key, item in d.items():
            if key.startswith("natives-") and "windows" in key:
                jar = lib_dir / item["path"]
                if jar.exists():
                    with zipfile.ZipFile(jar) as z:
                        for name in z.namelist():
                            if name.endswith(".dll"):
                                (ndir / Path(name).name).write_bytes(z.read(name))
    return ndir


def game_directory(settings) -> Path:
    """Папка игры: установленная папка клиента, иначе настройки."""
    if client_deploy.is_installed():
        return client_deploy.client_dir()
    saved = settings.game_dir()
    return Path(saved) if saved else default_game_dir()


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
        f.write(r.read())


def _drain_output(proc: subprocess.Popen, gdir: Path, log) -> None:
    """Пишет вывод игры в файл и в Журнал — иначе краши остаются невидимыми."""
    def run() -> None:
        try:
            with open(gdir / "game_output.log", "a",
                      encoding="utf-8", errors="replace") as f:
                for raw in proc.stdout:
                    line = raw.decode("utf-8", errors="replace").rstrip()
                    f.write(line + "\n")
                    log(line)
        except Exception:  # noqa: BLE001
            pass
    threading.Thread(target=run, daemon=True).start()


def launch(settings, log=print, progress=None) -> subprocess.Popen:
    def prog(pct: int, text: str) -> None:
        if progress is not None:
            progress(pct, text)

    gdir = game_directory(settings)

    # 1. Fabric-профиль (идемпотентно: если уже стоит — мгновенно)
    prog(5, "установка Fabric…")
    try:
        version_name = ensure_fabric(gdir, config.DEFAULT_MC_VERSION)
    except Exception as e:  # noqa: BLE001
        raise LauncherError(
            f"Не удалось подготовить Fabric-клиент: {e}. "
            "Проверьте доступ к meta.fabricmc.net и повторите.")
    log(f"fabric готов: {version_name}")
    prog(10, f"Fabric готов: {version_name}")

    versions_dir = gdir / "versions"
    exact = versions_dir / version_name / f"{version_name}.json"
    version_json = exact if exact.exists() else None
    if version_json is None and versions_dir.exists():
        candidates = sorted(p for p in versions_dir.glob("*-fabric-*.json"))
        version_json = candidates[-1] if candidates else None
    if version_json is None:
        raise LauncherError(f"Fabric-профиль не найден в {versions_dir}.")
    version_id = version_json.stem

    data = json.loads(version_json.read_text(encoding="utf-8"))

    # Профиль Fabric наследует ванильную версию (inheritsFrom):
    # подтягиваем её библиотеки, assetIndex и ссылку на jar игры.
    parent_id = data.get("inheritsFrom")
    if parent_id:
        log(f"fabric: наследует {parent_id}, подтягиваю данные ванильной версии")
        parent = _load_version_json(versions_dir, parent_id)
        libs = [l for l in list(data.get("libraries", []))
                + list(parent.get("libraries", [])) if resolve_library(l)]
        for key in ("assetIndex", "assets", "downloads", "type"):
            if not data.get(key) and parent.get(key):
                data[key] = parent[key]
        jar_id = parent_id
    else:
        libs = [l for l in data.get("libraries", []) if resolve_library(l)]
        jar_id = version_id

    # 2. Библиотеки (8 параллельных потоков)
    lib_dir = gdir / "libraries"
    missing = []
    seen = set()
    for lib in libs:
        d = resolve_library(lib)
        if d and d["path"] not in seen:
            seen.add(d["path"])
            dest = lib_dir / d["path"]
            if not dest.exists():
                missing.append((d, dest))
    if missing:
        counter = {"done": 0}
        lock = threading.Lock()

        def fetch_lib(item):
            d, dest = item
            try:
                _download(d["url"], dest)
            except OSError:
                pass
            finally:
                with lock:
                    counter["done"] += 1
                    n = counter["done"]
            if n % 5 == 0 or n == len(missing):
                prog(10 + int(12 * n / len(missing)),
                     f"библиотеки {n}/{len(missing)}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(fetch_lib, missing))
    prog(24, "библиотеки готовы")

    # 3. Jar игры — ванильный jar с именем родительской версии
    jar_dir = versions_dir / jar_id
    client_jar = jar_dir / f"{jar_id}.jar"
    if not client_jar.exists():
        cd = data.get("downloads", {}).get("client")
        if cd:
            prog(25, "загрузка jar игры…")
            log(f"клиент: {jar_id}.jar")
            _download(cd["url"], client_jar)
        else:
            raise LauncherError(
                "В профиле версии нет ссылки на jar игры.")

    classpath = os.pathsep.join(
        [str(lib_dir / resolve_library(l)["path"]) for l in libs if resolve_library(l)]
        + [str(client_jar)])

    natives = extract_natives(version_json.parent, libs, lib_dir)

    nick = settings.nickname()
    uid = offline_uuid(nick)

    # 4. Ресурсы игры (16 параллельных потоков)
    prog(28, "подготовка ресурсов…")
    assets_root = gdir / "assets"
    asset_index = data.get("assetIndex", {})
    index_id = asset_index.get("id", "legacy")
    index_path = assets_root / "indexes" / f"{index_id}.json"
    if asset_index and not index_path.exists():
        log("загрузка индекса ресурсов…")
        _download(asset_index["url"], index_path)

    objects = {}
    if index_path.exists():
        objects = json.loads(
            index_path.read_text(encoding="utf-8")).get("objects", {})
    todo = []
    for k, obj in objects.items():
        opath = assets_root / "objects" / obj["hash"][:2] / obj["hash"]
        if not opath.exists():
            todo.append((obj["hash"], opath))
    if todo:
        counter = {"done": 0}
        lock = threading.Lock()
        workers = 16  # параллельные загрузки; можно поднять до 24

        def fetch(item):
            h, opath = item
            try:
                _download(
                    f"https://resources.download.minecraft.net/{h[:2]}/{h}",
                    opath)
            except OSError:
                pass
            finally:
                with lock:
                    counter["done"] += 1
                    n = counter["done"]
            if n % 20 == 0 or n == len(todo):
                prog(30 + int(55 * n / len(todo)),
                     f"ресурсы {n}/{len(todo)}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(fetch, todo))
    prog(88, "ресурсы готовы")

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
                 .replace("${launcher_name}",
                          config.APP_NAME.replace(" ", ""))
                 .replace("${launcher_version}", config.APP_VERSION)
                 .replace("${classpath}", classpath)
                 .replace("${classpath_separator}", os.pathsep)
                 .replace("${library_directory}", str(lib_dir))
                 .replace("${user_properties}", "{}")
                 .replace("${resolution_width}", "1280")
                 .replace("${resolution_height}", "720"))

    jvm = [a for a in data.get("arguments", {}).get("jvm", [])
           if isinstance(a, str)]
    game_args = [a for a in data.get("arguments", {}).get("game", [])
                 if isinstance(a, str)]
    if not game_args and data.get("minecraftArguments"):
        game_args = data["minecraftArguments"].split(" ")

    cmd = [find_java(),
           f"-Xmx{settings.ram_gb()}G", f"-Xms{min(2, settings.ram_gb())}G",
           f"-Djava.library.path={natives}",
           "-XX:+UseG1GC", "-Dfile.encoding=UTF-8"]
    cmd += [rep(a) for a in jvm if not a.startswith(("-Xmx", "-Xms"))]
    cmd += ["-cp", classpath, data["mainClass"]]
    cmd += [rep(a) for a in game_args]

    prog(94, "запуск игры…")
    log(f"запуск: {version_id}, {settings.ram_gb()} ГБ, игрок {nick}")
    core_log.append(f"minecraft: {' '.join(cmd[:6])}…")
    proc = subprocess.Popen(cmd, cwd=str(gdir),
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    _drain_output(proc, gdir, log)
    prog(100, "игра запущена")
    return proc


def launch_in_thread(parent_widget, settings, on_log, on_error,
                     on_progress=None) -> None:
    from PyQt6.QtCore import QThread, pyqtSignal

    class _Worker(QThread):
        log = pyqtSignal(str)
        error = pyqtSignal(str)
        progress = pyqtSignal(int, str)

        def run(self_inner) -> None:
            try:
                kwargs = {}
                if on_progress is not None:
                    kwargs["progress"] = self_inner.progress.emit
                launch(settings, self_inner.log.emit, **kwargs)
            except LauncherError as e:
                self_inner.error.emit(str(e))
            except Exception as e:  # noqa: BLE001
                self_inner.error.emit(f"{type(e).__name__}: {e}")

    w = _Worker(parent_widget)
    w.log.connect(on_log)
    w.error.connect(on_error)
    if on_progress is not None:
        w.progress.connect(on_progress)
    w.start()
    if not hasattr(parent_widget, "_workers"):
        parent_widget._workers = []
    parent_widget._workers.append(w)
