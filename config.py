import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "settings.json"

DEFAULT_CONFIG = {
    "qemu_path": str(BASE_DIR / "bin" / "qemu" / "qemu-system-x86_64.exe"),
    "adb_path": str(BASE_DIR / "bin" / "adb" / "adb.exe"),
    "disk_image": str(BASE_DIR / "images" / "android.qcow2"),
    "iso_image": "",
    "ram_mb": 4096,
    "cpu_cores": 4,
    "adb_port": 5555,
    "resolution": "1280x720"
}


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for key, value in DEFAULT_CONFIG.items():
            data.setdefault(key, value)
        return data
    except (json.JSONDecodeError, OSError):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()


def save_config(data: dict) -> None:
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def ensure_dirs() -> None:
    for folder in ("bin/qemu", "bin/adb", "images"):
        os.makedirs(BASE_DIR / folder, exist_ok=True)