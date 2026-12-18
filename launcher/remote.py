import requests
from typing import Dict, Any

# ВАЖНО: меняй эту строку при каждом релизе (например, "1.0.0" -> "1.0.1")
LAUNCHER_VERSION = "1.0.0"

UPDATE_URL = "https://raw.githubusercontent.com/Brukill1/Rob-World-Launcher/main/update.json"

def fetch_json(url: str) -> Dict[str, Any]:
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()

def fetch_latest() -> Dict[str, Any]:
    """Информация о последней версии с сервера: version, url, notes."""
    return fetch_json(UPDATE_URL)
