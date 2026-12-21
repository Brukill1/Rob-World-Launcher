"""Константы приложения. Перед сборкой поменяй значения со знаком `<-`."""
import os

APP_NAME = "Rob World"
ORG_NAME = "RobWorld"
APP_VERSION = "1.0.4"
LAUNCHER_EXE_NAME = "Rob World.exe"
MARKER_FILE = "installed.flag"

GITHUB_REPO = "Brukill1/Rob-World-Launcher"
DISCORD_URL = "https://discord.gg/your-invite"          # <- твоя ссылка Discord

# Ссылка на zip клиента в GitHub-релизе (тег robworld-client-1.0.0)
CLIENT_URL = ("https://github.com/Brukill1/Rob-World-Launcher/releases/download/"
              "robworld-client-1.0.0/robworld-client-1.0.0.jar")

ACCENT = "#ff3b4e"
ACCENT_DARK = "#c9202f"
PURPLE = "#7828a0"
PURPLE_DARK = "#3d1259"
BG_DARK = "#0a060e"
TEXT = "#f2eef7"
TEXT_DIM = "#b9a8c9"
TEXT_MUTE = "#8a7a99"
CORNER_RADIUS = 16

DEFAULT_SERVER_HOST = "play.robworld.example"           # <- адрес сервера
DEFAULT_SERVER_PORT = 25565

DEFAULT_MC_VERSION = "1.21.1"


DEFAULT_INSTALL_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "RW Launcher"
)

SUPPORT_URL = DISCORD_URL  # <- ссылка на тех.поддержку (можно ту же, что Discord)
SOCIAL_LINKS = {
    "Discord": "https://discord.gg/your-invite",
    "Telegram": "https://t.me/your-channel",
    "YouTube": "https://youtube.com/@your-channel",
    "VK": "https://vk.com/your-group",
}


def update_json_url() -> str:
    return f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/update.json"
