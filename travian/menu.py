"""Telegram inline menus. Incomplete taps stay here. Complete commands are queued."""

from travian.automations import AUTOMATIONS
from travian.functions.adventure import resolve_command as adventure_command
from travian.functions.buildings import category_menu, resolve_command as buildings_command
from travian.keyboard import button, with_home
from travian.store import ALERT_KEYS, NOTIFY_KEYS, alert_flags, flags, load, update

ALERT_LABELS = (
    ("incoming", "Incoming"),
    ("storage", "Storage"),
)
NOTIFY_LABELS = (
    ("farm_list", "Farm results"),
    ("adventure", "Adventure results"),
)
ALERT_RANGES = ((60, 180, "1-3 min"), (180, 300, "3-5 min"), (300, 420, "5-7 min"))


def home_menu() -> dict:
    return {
        "type": "menu",
        "text": "Travian Bot",
        "buttons": [
            [button("Village", "go:summary"), button("Buildings", "go:buildings")],
            [button("Farm lists", "go:farms"), button("Adventure", "go:adventure")],
            [button("Tasks", "go:tasks"), button("Settings", "m:settings")],
        ],
    }


def settings_menu() -> dict:
    return {
        "type": "menu",
        "text": "Settings",
        "buttons": with_home(
            [
                [button("Alerts", "m:alerts")],
                [button("Notifications", "m:notify")],
                [button("Automations", "m:auto")],
            ]
        ),
    }


def automations_menu() -> dict:
    config = load()
    rows = []
    for module in AUTOMATIONS.values():
        rows.extend(module.telegram_menu(config))
    return {
        "type": "menu",
        "text": "Automations are shared. Result messages are per chat.",
        "buttons": with_home(rows),
    }


def alerts_menu(chat_id) -> dict:
    config = load()
    current = alert_flags(config, chat_id)
    rows = []
    for key, label in ALERT_LABELS:
        state = "on" if current.get(key) else "off"
        nxt = "0" if current.get(key) else "1"
        rows.append([button(f"{label}: {state}", f"al:{key}:{nxt}")])
        interval = config["alert_intervals"][key]
        choices = []
        for low, high, text in ALERT_RANGES:
            mark = "• " if interval["interval_min"] == low and interval["interval_max"] == high else ""
            choices.append(button(f"{mark}{text}", f"al:{key}:i:{low}:{high}"))
        rows.append(choices)
    return {
        "type": "menu",
        "text": "Alerts check every village. The interval is shared.",
        "buttons": with_home(rows),
    }


def notify_menu(chat_id) -> dict:
    current = flags(load(), chat_id)
    rows = []
    for key, label in NOTIFY_LABELS:
        state = "on" if current.get(key) else "off"
        nxt = "0" if current.get(key) else "1"
        rows.append([button(f"{label}: {state}", f"n:{key}:{nxt}")])
    return {"type": "menu", "text": "Notifications for this chat", "buttons": with_home(rows)}


def _toggle_alert(chat_id, key: str, enabled: bool) -> None:
    def mutate(config):
        chat = config["alerts"].setdefault(str(chat_id), {})
        chat[key] = enabled
        if enabled:
            config["clocks"][f"alert:{key}"] = 0

    update(mutate)


def _alert_interval(key: str, low: int, high: int) -> None:
    def mutate(config):
        config["alert_intervals"][key] = {"interval_min": low, "interval_max": high}

    update(mutate)


def _toggle_notification(chat_id, key: str, enabled: bool) -> None:
    def mutate(config):
        chat = config["notifications"].setdefault(str(chat_id), {})
        chat[key] = enabled

    update(mutate)


def _task(function: str, params: dict) -> dict:
    return {"type": "task", "function": function, "params": params}


def on_callback(data: str, session: dict, chat_id) -> dict:
    if data in {"m:home", "m:start"}:
        return home_menu()
    if data == "m:settings":
        return settings_menu()
    if data == "m:alerts":
        return alerts_menu(chat_id)
    if data == "m:notify":
        return notify_menu(chat_id)
    if data == "m:auto":
        return automations_menu()
    if data.startswith("al:"):
        parts = data.split(":")
        if len(parts) == 3 and parts[1] in ALERT_KEYS:
            _toggle_alert(chat_id, parts[1], parts[2] == "1")
        elif len(parts) == 5 and parts[2] == "i" and parts[1] in ALERT_KEYS:
            _alert_interval(parts[1], int(parts[3]), int(parts[4]))
        return alerts_menu(chat_id)
    if data.startswith("n:"):
        _, key, value = data.split(":")
        if key in NOTIFY_KEYS:
            _toggle_notification(chat_id, key, value == "1")
        return notify_menu(chat_id)
    if data.startswith("au:"):
        for module in AUTOMATIONS.values():
            outcome = module.resolve_command(data, session)
            if outcome:
                if outcome.get("menu") == "automations":
                    return automations_menu()
                return outcome
        return automations_menu()
    if data == "go:summary":
        return _task("village_summary", {"action": "read"})
    if data == "go:buildings":
        return category_menu()
    if data == "go:farms":
        return _task("farm_list", {"action": "start"})
    if data == "go:adventure":
        return _task("adventure", {"action": "list"})
    if data == "go:tasks":
        return _task("tasks", {"action": "collect", "tasks": True, "daily": True})
    if data.startswith("b:"):
        return buildings_command(data, session) or home_menu()
    if data.startswith("a:"):
        return adventure_command(data, session) or home_menu()
    return home_menu()
