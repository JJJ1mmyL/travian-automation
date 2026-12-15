"""Warehouse and granary within one hour of full or empty."""

name = "storage"
HOUR = 3600
RESOURCES = ("lumber", "clay", "iron", "crop")


def subscribers(config: dict) -> list:
    from travian.store import alert_flags

    return [
        str(chat_id)
        for chat_id in config["allow_chat_ids"]
        if alert_flags(config, chat_id).get(name)
    ]


def due(config: dict, now: float) -> list | None:
    people = subscribers(config)
    if not people:
        return None
    if now < float(config["clocks"].get(f"alert:{name}") or 0):
        return None
    return people


def _previous(value) -> list:
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def _village_id(identity: str) -> str:
    return identity.split("|", 1)[0]


def _clock(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def _hit(stock: int, capacity: int, production: int) -> tuple[str, str] | None:
    if capacity and stock >= capacity:
        return "full", _clock(0)
    if stock <= 0:
        return "empty", _clock(0)
    if production > 0 and capacity > stock:
        seconds = int((capacity - stock) * 3600 / production)
        if seconds <= HOUR:
            return "full", _clock(seconds)
    if production < 0 and stock > 0:
        seconds = int(stock * 3600 / -production)
        if seconds <= HOUR:
            return "empty", _clock(seconds)
    return None


def hits(village: dict) -> list[dict]:
    data = village.get("storage") or {}
    stock = data.get("stock") or {}
    production = data.get("production_per_hour") or {}
    warehouse = int(data.get("warehouse_capacity") or 0)
    granary = int(data.get("granary_capacity") or 0)
    found = []
    for resource in RESOURCES:
        capacity = granary if resource == "crop" else warehouse
        state = _hit(int(stock.get(resource) or 0), capacity, int(production.get(resource) or 0))
        if state is None:
            continue
        kind, timer = state
        found.append(
            {
                "identity": f"{village['id']}|{resource}|{kind}",
                "resource": resource,
                "kind": kind,
                "timer": timer,
            }
        )
    return found


def evaluate(result: dict, previous) -> tuple[list[str], list]:
    stored = _previous(previous)
    if result.get("error"):
        return [f"Storage check failed: {result['error']}"], stored
    if result.get("storage_error"):
        return [f"Storage check failed: {result['storage_error']}"], stored
    remembered = []
    messages = []
    for village in result.get("villages") or []:
        if village.get("storage_error"):
            remembered.extend(item for item in stored if _village_id(item) == village["id"])
            continue
        if "storage" not in village:
            remembered.extend(item for item in stored if _village_id(item) == village["id"])
            continue
        rows = hits(village)
        seen = {item for item in stored if _village_id(item) == village["id"]}
        new_rows = [row for row in rows if row["identity"] not in seen]
        remembered.extend(row["identity"] for row in rows)
        if not new_rows:
            continue
        lines = [village["name"]]
        for row in new_rows:
            lines.append(f"{row['resource']} {row['kind']} in {row['timer']}")
        messages.append("\n".join(lines)[:3500])
    return messages, remembered
