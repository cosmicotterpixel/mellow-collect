"""Sparning till en JSON-fil (standard: ~/.mellow-collect/save.json)."""
import json
import os


def save_dir():
    return os.environ.get("MELLOW_HOME") or os.path.join(os.path.expanduser("~"), ".mellow-collect")


def save_path():
    return os.path.join(save_dir(), "save.json")


def load():
    try:
        with open(save_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write(data):
    try:
        os.makedirs(save_dir(), exist_ok=True)
        tmp = save_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, save_path())
        return True
    except OSError:
        return False


def exists():
    return os.path.isfile(save_path())


def delete():
    try:
        os.remove(save_path())
    except OSError:
        pass
