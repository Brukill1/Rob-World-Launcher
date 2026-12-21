#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Авторелиз Rob World.

Использование:
    python release.py 1.0.4
    python release.py 1.0.4 --notes "Список изменений через \\n"

Скрипт сам: поднимает APP_VERSION в config.py, обновляет update.json,
собирает exe через PyInstaller, коммитит и пушит в GitHub.
Релиз на сайте (Releases -> Draft a new release) делаешь вручную —
скрипт подскажет это в конце.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "src" / "robworld" / "config.py"
UPDATE_JSON = ROOT / "update.json"
SPEC = ROOT / "RobWorld.spec"
REPO_FALLBACK = "Brukill1/Rob-World-Launcher"


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    print(">", " ".join(str(c) for c in cmd))
    return subprocess.run(cmd, check=True, cwd=ROOT, **kwargs)


def read_repo() -> str:
    """Достаёт GITHUB_REPO из config.py, если он там есть."""
    if CONFIG.exists():
        m = re.search(r'GITHUB_REPO\s*=\s*"([^"]+)"', CONFIG.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return REPO_FALLBACK


def bump_version(new_ver: str) -> None:
    if not re.fullmatch(r"\d+\.\d+\.\d+", new_ver):
        raise SystemExit(f"Версия должна быть вида X.Y.Z, получено: {new_ver!r}")
    text = CONFIG.read_text(encoding="utf-8")
    new_text, n = re.subn(
        r'APP_VERSION\s*=\s*"[^"]*"',
        f'APP_VERSION = "{new_ver}"',
        text,
    )
    if n != 1:
        raise SystemExit(f"Не нашёл ровно одно APP_VERSION в {CONFIG} (найдено {n})")
    CONFIG.write_text(new_text, encoding="utf-8")


def write_update_json(new_ver: str, notes: str) -> None:
    notes = notes.replace(chr(92) + "n", chr(10))  # \\n из аргумента -> настоящий перенос
    repo = read_repo()
    data = {
        "version": new_ver,
        "url": f"https://github.com/{repo}/releases/latest/download/RobWorld.exe",
        "notes": notes,
    }
    UPDATE_JSON.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def build() -> None:
    if not SPEC.exists():
        raise SystemExit(f"Не найден spec-файл: {SPEC}")
    run([sys.executable, "-m", "PyInstaller", str(SPEC), "--noconfirm"])


def git_commit_push(new_ver: str) -> None:
    run(["git", "add", "-A"])
    # если коммитить нечего — не падаем
    staged = subprocess.run(
        ["git", "diff", "--cached", "--quiet"], cwd=ROOT
    ).returncode
    if staged == 0:
        print("Нет изменений для коммита — пропускаю commit/push.")
        return
    run(["git", "commit", "-m", f"v{new_ver}: авторелиз"])
    run(["git", "push", "origin", "main"])


def gh_available() -> bool:
    try:
        subprocess.run(["gh", "--version"], capture_output=True, check=True)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit("Укажи версию: python release.py 1.0.4")
    new_ver = args[0]
    if not re.fullmatch(r"\d+\.\d+\.\d+", new_ver):
        raise SystemExit(f"Версия должна быть вида X.Y.Z, получено: {new_ver!r}")

    notes = " ".join(args[1:]) if len(args) > 1 else f"Обновление {new_ver}"

    print(f"=== Подготовка релиза v{new_ver} ===")
    bump_version(new_ver)
    print(f"  config.py -> APP_VERSION = {new_ver!r}")

    write_update_json(new_ver, notes)
    print(f"  update.json -> {UPDATE_JSON.read_text(encoding='utf-8').strip()}")

    build()
    print("  Сборка готова: dist/RobWorld.exe")

    git_commit_push(new_ver)
    print("  Код отправлен на GitHub")

    repo = read_repo()
    exe = ROOT / "dist" / "RobWorld.exe"
    print()
    print("=== Осталось вручную ===")
    if gh_available():
        print(
            f"gh release create v{new_ver} {exe.relative_to(ROOT)} "
            f'--title "Rob World {new_ver}" --notes "{notes}"'
        )
    else:
        print(
            f"1. Открой https://github.com/{repo}/releases\n"
            "2. Draft a new release -> тег v" + new_ver + "\n"
            "3. Перетащи файл: " + str(exe) + "\n"
            "4. Publish release"
        )


if __name__ == "__main__":
    main()
