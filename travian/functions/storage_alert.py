"""Storage alert. One read of every village's resources."""

from travian.modules.overview import read_storage_alert

name = "storage_alert"


def run(page, params: dict) -> dict:
    data = read_storage_alert(page)
    data["action"] = "read"
    return data


def telegram_menu(context: dict):
    return None


def resolve_command(data: str, session: dict):
    return None


def to_telegram_message(result: dict) -> str:
    if result.get("storage_error"):
        return f"Storage check failed: {result['storage_error']}"
    if result.get("error"):
        return f"Storage check failed: {result['error']}"
    return ""
