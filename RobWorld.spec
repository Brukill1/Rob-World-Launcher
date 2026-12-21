# -*- mode: python ; coding: utf-8 -*-
# Сборка: pyinstaller RobWorld.spec
import os

ROOT = os.path.abspath(SPECPATH)  # noqa: F821
RES = os.path.join(ROOT, "src", "robworld", "resources")

a = Analysis(
    ['src/robworld/__main__.py'],
    pathex=[],
    binaries=[],
    datas = [
        ('src/robworld/resources/backgrounds', 'robworld/resources/backgrounds'),
        ('src/robworld/resources/news', 'robworld/resources/news'),
    ],

    hiddenimports=[],
    hookspath=[],
    hooks_runtime_hooks=[],
    runtime_hooks=[],
    excludes=[],
)

pyz = PYZ(a.pure)


exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name="RobWorld",
    icon=os.path.join(RES, "icon.ico"),
    console=False,          # windowed
    upx=True,
    version=None,
)
