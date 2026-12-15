"""Incoming alert. Overview first, rally point only for villages under attack."""

from travian.modules.overview import read_incoming_alert

name = "incoming_alert"


def run(page, params: dict) -> dict:
    data = read_incoming_alert(page)
    data["action"] = "read"
    return data


def telegram_menu(context: dict):
    return None


def resolve_command(data: str, session: dict):
    return None


def to_telegram_message(result: dict) -> str:
    if result.get("error"):
        return f"Incoming check failed: {result['error']}"
    return ""
