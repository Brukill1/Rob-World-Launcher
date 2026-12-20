import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robworld.core.paths import app_base, resource_path, exe_dir


def test_resource_path_exists():
    bg = resource_path("background.png")
    assert bg.is_absolute()
    assert str(app_base()) in str(bg)


def test_exe_dir_is_dir():
    assert exe_dir().exists()
