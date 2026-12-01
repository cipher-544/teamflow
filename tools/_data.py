import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Fixed "today" for the simulation, so results are identical on every run
SIMULATED_TODAY = "2026-11-28"


def load_json(filename: str) -> dict:
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def ok(data: dict) -> dict:
    return {"ok": True, "data": data}


def err(error_type: str, message: str) -> dict:
    return {"ok": False, "error": {"type": error_type, "message": message}}