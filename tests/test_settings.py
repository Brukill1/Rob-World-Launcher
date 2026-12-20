import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robworld.core.settings import Settings


def test_roundtrip(qtbot=None):
    s = Settings()
    s.set_ram_gb(8)
    assert s.ram_gb() == 8
    s.set_nickname("bruk")
    assert s.nickname() == "bruk"
    s.set_auto_update(False)
    assert s.auto_update() is False
    # возврат к дефолтам для чистоты
    s.set_ram_gb(4)
    s.set_nickname("Player")
    s.set_auto_update(True)
