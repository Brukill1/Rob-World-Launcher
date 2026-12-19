"""Сетевые данные проекта: новости, обновления, манифест целостности."""
import json
import urllib.request

# Замени ТВОЙ_НИК и rob-world-launcher на свой ник и имя репозитория
NEWS_URL = "https://raw.githubusercontent.com/Brukill1/rob-world-launcher/main/news.json"
UPDATE_URL = "https://raw.githubusercontent.com/Brukill1/rob-world-launcher/main/update.json"
MANIFEST_URL = "https://raw.githubusercontent.com/Brukill1/rob-world-launcher/main/manifest.json"

# Версия лаунчера: поднимай при каждом релизе
LAUNCHER_VERSION = "1.0.2"


def fetch_json(url: str, timeout: int = 10):
    request = urllib.request.Request(url, headers={"User-Agent": "RobWorldLauncher"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_news() -> list:
    """Новости: [{"date": "...", "title": "...", "text": "..."}, ...]."""
    return fetch_json(NEWS_URL)


def fetch_latest() -> dict:
    """Информация о последней версии с сервера: version, url, notes."""
    return fetch_json(UPDATE_URL)


def check_update(current: str):
    """dict с версией и ссылкой, если удалённая версия новее, иначе None."""
    info = fetch_latest()
    remote_ver = tuple(int(part) for part in str(info["version"]).split("."))
    local_ver = tuple(int(part) for part in current.split("."))
    return info if remote_ver > local_ver else None
