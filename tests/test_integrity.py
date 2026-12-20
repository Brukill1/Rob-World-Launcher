import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from robworld.services.integrity import build_manifest, check


def test_check(tmp_path):
    root = tmp_path / "client"
    root.mkdir()
    (root / "a.txt").write_text("hello", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / "b.bin").write_bytes(b"\x00\x01")

    manifest = build_manifest(root)
    assert check(root, manifest) == []

    (root / "a.txt").write_text("changed", encoding="utf-8")
    (root / "extra.txt").write_text("x", encoding="utf-8")
    (root / "sub" / "b.bin").unlink()

    problems = check(root, manifest)
    assert any("изменён: a.txt" in p for p in problems)
    assert any("лишний файл: extra.txt" in p for p in problems)
    assert any("отсутствует: sub/b.bin" in p for p in problems)
