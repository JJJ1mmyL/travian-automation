"""New incoming waves. One message per defender village."""

from collections import Counter

name = "incoming"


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


def evaluate(result: dict, previous) -> tuple[list[str], list]:
    stored = _previous(previous)
    if result.get("error"):
        return [f"Incoming check failed: {result['error']}"], stored
    remembered = []
    messages = []
    for village in result.get("villages") or []:
        if village.get("incoming_error"):
            remembered.extend(item for item in stored if _village_id(item) == village["id"])
            continue
        if "incoming" not in village:
            remembered.extend(item for item in stored if _village_id(item) == village["id"])
            continue
        rows = village["incoming"]
        seen = Counter(item for item in stored if _village_id(item) == village["id"])
        new_rows = []
        for row in rows:
            identity = row["identity"]
            if seen[identity]:
                seen[identity] -= 1
            else:
                new_rows.append(row)
        remembered.extend(row["identity"] for row in rows)
        if not new_rows:
            continue
        lines = [village["name"], "new incoming"]
        groups: list[tuple] = []
        counts: Counter = Counter()
        for row in new_rows:
            key = (row["type"], row["attacker"], row["attacker_village"], row["arrival"])
            if key not in counts:
                groups.append(key)
            counts[key] += 1
        for key in groups:
            type_word, attacker, origin, arrival = key
            word = type_word[:-1] if counts[key] == 1 and type_word.endswith("s") else type_word
            lines.append(f"{counts[key]} {word} from {attacker} ({origin}) at {arrival}")
        messages.append("\n".join(lines)[:3500])
    return messages, remembered
