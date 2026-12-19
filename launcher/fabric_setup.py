"""Установка Fabric, сборка клиента и запуск игры Rob World."""
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

import minecraft_launcher_lib

# Версии, под которые собран твой мод. Меняются в одном месте.
ROB_MC_VERSION = "1.21.11"
ROB_FABRIC_VERSION = None  # None = последняя доступная версия loader

# Локальная папка со сборкой клиента (моды и ресурспак)
PACK_DIR = Path(__file__).resolve().parent.parent / "clientpack"


# ---------- Установка версий ----------

def ensure_vanilla(mc_dir: str, on_status=None, on_progress=None) -> None:
    """Ванильный клиент должен стоять до установки Fabric."""
    for info in minecraft_launcher_lib.utils.get_installed_versions(mc_dir):
        if info["id"] == ROB_MC_VERSION:
            return
    if on_status:
        on_status(f"Скачивание Minecraft {ROB_MC_VERSION}...")
    callback = {
        "setStatus": (lambda s: on_status(s)) if on_status else (lambda s: None),
        "setProgress": (lambda v: on_progress(v, 100)) if on_progress else None,
        "setMax": (lambda m: on_progress(0, m)) if on_progress else None,
    }
    callback = {key: value for key, value in callback.items() if value is not None}
    minecraft_launcher_lib.install.install_minecraft_version(
        ROB_MC_VERSION, mc_dir, callback=callback)


def find_installed_fabric_versions(mc_dir: str) -> list:
    """Все установленные fabric-версии."""
    return [info["id"]
            for info in minecraft_launcher_lib.utils.get_installed_versions(mc_dir)
            if "fabric-loader" in info["id"]]


def _fabric_version_name(mc_dir: str, mc_version: str = ROB_MC_VERSION) -> str:
    """Имя fabric-версии для запуска: ищем среди установленных, иначе собираем."""
    candidates = [vid for vid in find_installed_fabric_versions(mc_dir)
                  if vid.endswith(f"-{mc_version}")]
    if candidates:
        return candidates[-1]
    loader = minecraft_launcher_lib.fabric.get_latest_loader_version()
    return f"fabric-loader-{loader}-{mc_version}"


def is_fabric_installed(mc_dir: str, mc_version: str = ROB_MC_VERSION) -> bool:
    """Установлена ли fabric-версия поверх нужного Minecraft."""
    return bool([vid for vid in find_installed_fabric_versions(mc_dir)
                 if vid.endswith(f"-{mc_version}")])


def ensure_fabric(mc_dir: str, on_status=None) -> str:
    """Ставит Fabric, если его ещё нет. Возвращает имя версии для запуска.

    Три попытки с паузой: сеть к maven.fabricmc.net иногда обрывается,
    а обрезанная установка ломает запуск (ClassNotFoundException).
    """
    if is_fabric_installed(mc_dir):
        return _fabric_version_name(mc_dir)

    if on_status:
        on_status("Устанавливаем Fabric...")
    last_error = None
    for attempt in range(1, 4):
        try:
            minecraft_launcher_lib.fabric.install_fabric(
                ROB_MC_VERSION, mc_dir,
                callback={"setStatus": (lambda s: on_status(s))
                          if on_status else (lambda s: None)},
            )
            return _fabric_version_name(mc_dir)
        except Exception as error:
            last_error = error
            if on_status:
                on_status(f"Fabric: попытка {attempt} из 3 не удалась, пробуем ещё...")
            time.sleep(5)
    raise RuntimeError(f"Не удалось установить Fabric после 3 попыток: {last_error}")


# ---------- Сборка клиента ----------

def deploy_client_pack(mc_dir: str) -> list:
    """Кладёт моды и ресурспаки из clientpack в игру. Возвращает список файлов."""
    mc = Path(mc_dir)
    copied = []

    mods_src = PACK_DIR / "mods"
    if mods_src.is_dir():
        mods_dir = mc / "mods"
        mods_dir.mkdir(exist_ok=True)
        for jar in mods_src.glob("*.jar"):
            shutil.copy2(jar, mods_dir / jar.name)
            copied.append(jar.name)

    rp_src = PACK_DIR / "resourcepacks"
    if rp_src.is_dir():
        rp_dir = mc / "resourcepacks"
        rp_dir.mkdir(exist_ok=True)
        for pack in rp_src.glob("*.zip"):
            shutil.copy2(pack, rp_dir / pack.name)
            copied.append(pack.name)

    enable_resource_pack(str(mc))
    return copied


def enable_resource_pack(mc_dir: str) -> None:
    """Включает robworld.zip в options.txt, если ещё не включён."""
    options = Path(mc_dir) / "options.txt"
    lines = options.read_text(encoding="utf-8").splitlines() if options.is_file() else []

    wanted = 'resourcePacks:["vanilla","file/robworld.zip"]'
    for i, line in enumerate(lines):
        if line.startswith("resourcePacks:"):
            if "robworld.zip" in line:
                return  # уже включён, не трогаем выбор игрока
            lines[i] = wanted
            break
    else:
        lines.append(wanted)
    options.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------- Запуск ----------

def _offline_uuid(nickname: str) -> str:
    """UUID офлайн-игрока по правилам Minecraft: md5 от 'OfflinePlayer:<ник>'."""
    return str(uuid.uuid3(uuid.UUID(bytes=b"\0" * 16), "OfflinePlayer:" + nickname))


def build_command(nickname: str, ram: int, mc_dir: str,
                  fabric_version: str, executable: str | None = None) -> list:
    """Команда запуска Minecraft с Fabric, ником и памятью из настроек."""
    options = {
        "username": nickname,
        "uuid": _offline_uuid(nickname),
        "token": "0",
        "jvmArguments": [f"-Xmx{ram}G", f"-Xms{max(ram // 2, 2)}G"],
    }
    if executable:
        options["executablePath"] = executable
    return minecraft_launcher_lib.command.get_minecraft_command(
        fabric_version, mc_dir, options)


def run_game(cmd: list, mc_dir: str) -> int:
    """Запуск игры и ожидание завершения (код возврата)."""
    return subprocess.Popen(cmd, cwd=mc_dir).wait()
