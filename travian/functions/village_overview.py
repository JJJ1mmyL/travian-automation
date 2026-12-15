"""One pass over every village for incoming and storage alerts."""

from travian.modules.overview import read_overview

name = "village_overview"


def run(page, params: dict) -> dict:
    alerts = params.get("alerts") or ["incoming", "storage"]
    data = read_overview(page, incoming="incoming" in alerts, storage="storage" in alerts)
    data["action"] = "read"
    return data


def telegram_menu(context: dict):
    return None


def resolve_command(data: str, session: dict):
    return None


def to_telegram_message(result: dict) -> str:
    if result.get("error"):
        return f"Village overview failed: {result['error']}"
    villages = result.get("villages") or []
    return f"Villages {len(villages)}"
