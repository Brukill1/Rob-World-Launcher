"""Конвертирует resources/logo.png в icon.ico со всеми нужными размерами."""
from PIL import Image
from pathlib import Path

src = Path("resources/logo.png")
img = Image.open(src).convert("RGBA")

sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
img.save("resources/icon.ico", format="ICO", sizes=sizes)
print("Готово: resources/icon.ico")
