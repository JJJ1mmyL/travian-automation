"""Incoming alert reads the overview and attacked rally points. Storage reads one resources page."""

import random
import re
import time
from urllib.parse import urljoin

from travian.browser import WAIT_FOR_TIMEOUT_MS
from travian.modules.resources import parse_int
from travian.paths import BUILDING, VILLAGE_OVERVIEW, VILLAGE_RESOURCES

TYPE_WORDS = {
    "inRaid": "raids",
    "inAttack": "attacks",
    "inSupply": "reinforcements",
    "inReinforcement": "reinforcements",
}
RESOURCE_ORDER = ("lumber", "clay", "iron", "crop")
_ARRIVAL = re.compile(r"\d{1,2}:\d{2}:\d{2}")
_MAX_PAGES = 20


def _pause() -> None:
    time.sleep(random.uniform(2, 5))


def _villages(page) -> list:
    page.goto(VILLAGE_OVERVIEW, wait_until="domcontentloaded")
    page.locator("#overview td.vil a[href*='newdid=']").first.wait_for(timeout=WAIT_FOR_TIMEOUT_MS)
    raw = page.evaluate(
        """() => [...document.querySelectorAll("#overview tbody tr")].map((row) => {
            const link = row.querySelector("td.vil a[href*='newdid=']");
            if (!link) return null;
            const match = (link.getAttribute("href") || "").match(/newdid=(\\d+)/);
            const att = row.querySelector("td.att");
            let attack = null;
            if (att) attack = Boolean(att.querySelector("img.att1, img.att3"));
            return {
                id: match ? match[1] : "",
                name: (link.textContent || "").replace(/[\\u202a-\\u202e\\u2066-\\u2069]/g, "").replace(/\\s+/g, " ").trim(),
                attack,
            };
        }).filter(Boolean)"""
    )
    villages = []
    seen = set()
    for item in raw or []:
        village_id = str(item.get("id") or "")
        if not village_id or village_id in seen:
            continue
        seen.add(village_id)
        attack = item.get("attack")
        villages.append(
            {
                "id": village_id,
                "name": item.get("name") or village_id,
                "attack": attack if isinstance(attack, bool) else None,
            }
        )
    return villages


def _attacker_name(headline: str, defender: str, type_word: str) -> str:
    text = headline
    if defender and text.endswith(defender):
        text = text[: -len(defender)].strip(" -")
    if type_word and text.lower().endswith(" " + type_word):
        text = text[: -(len(type_word) + 1)].strip()
    return text


def _incoming_page(page) -> tuple[list, str]:
    raw = page.evaluate(
        """() => {
            const clean = (value) => (value || "")
                .replace(/[\\u202a-\\u202e\\u2066-\\u2069]/g, "")
                .replace(/\\s+/g, " ")
                .trim();
            const rows = [...document.querySelectorAll("#build table.troop_details")].map((table) => {
                const role = table.querySelector("td.role a");
                const headline = table.querySelector("td.troopHeadline a");
                const at = table.querySelector("tbody.infos .at");
                const kindMatch = String(table.className).match(/\\bin[A-Za-z]+/);
                const origin = role ? ((role.getAttribute("href") || "").match(/d=(\\d+)/) || [])[1] : "";
                return {
                    kind: kindMatch ? kindMatch[0] : "",
                    origin_id: origin || "",
                    attacker_village: clean(role ? role.textContent : ""),
                    headline: clean(headline ? headline.textContent : ""),
                    arrival: clean(at ? at.textContent : ""),
                };
            });
            const next = document.querySelector(".paginator a.next");
            return {rows, next: next ? next.getAttribute("href") || "" : ""};
        }"""
    )
    return raw["rows"], raw["next"]


def _read_incoming(page, village: dict) -> list | None:
    _pause()
    url = f"{BUILDING}?newdid={int(village['id'])}&id=16&tt=1&filter=1&subfilters=1"
    rows = []
    seen = set()
    for _ in range(_MAX_PAGES):
        if url in seen:
            break
        seen.add(url)
        page.goto(url, wait_until="domcontentloaded")
        try:
            page.locator("#build").wait_for(timeout=WAIT_FOR_TIMEOUT_MS)
        except Exception:
            return None
        build_class = page.locator("#build").get_attribute("class") or ""
        if "gid16" not in build_class.split():
            return None
        batch, nxt = _incoming_page(page)
        for item in batch:
            arrival = _ARRIVAL.search(item.get("arrival") or "")
            origin = item.get("origin_id") or ""
            kind = item.get("kind") or ""
            if not arrival or not origin or not kind:
                continue
            type_word = TYPE_WORDS.get(kind, kind)
            attacker = _attacker_name(item.get("headline") or "", village["name"], type_word)
            clock = arrival.group()
            rows.append(
                {
                    "identity": f"{village['id']}|{kind}|{origin}|{clock}",
                    "type": type_word,
                    "attacker": attacker or item.get("attacker_village") or "unknown",
                    "attacker_village": item.get("attacker_village") or "",
                    "arrival": clock,
                }
            )
        if not nxt:
            break
        url = urljoin(page.url, nxt)
        _pause()
    return rows


def _cell_figures(cell: dict | None) -> tuple[int, int, int]:
    if not cell:
        return 0, 0, 0
    stock = parse_int(cell.get("text") or "")
    title = cell.get("title") or ""
    capacity = 0
    production = 0
    pair = re.search(r"(-?\d[\d,]*)\s*/\s*(-?\d[\d,]*)", title)
    if pair:
        stock = parse_int(pair.group(1))
        capacity = parse_int(pair.group(2))
    hourly = re.search(r"(-?\d[\d,]*)\s*/\s*h", title, re.I)
    if hourly:
        production = parse_int(hourly.group(1))
    return stock, capacity, production


def _read_storage_page(page) -> dict:
    page.goto(VILLAGE_RESOURCES, wait_until="domcontentloaded")
    page.locator("#overview td.lum").first.wait_for(timeout=WAIT_FOR_TIMEOUT_MS)
    raw = page.evaluate(
        """() => [...document.querySelectorAll("#overview tbody tr")].map((row) => {
            const link = row.querySelector("td.vil a[href*='newdid=']");
            if (!link) return null;
            const match = (link.getAttribute("href") || "").match(/newdid=(\\d+)/);
            const cell = (name) => {
                const el = row.querySelector("td." + name);
                if (!el) return null;
                return {text: el.textContent || "", title: el.getAttribute("title") || ""};
            };
            return {
                id: match ? match[1] : "",
                name: (link.textContent || "").replace(/[\\u202a-\\u202e\\u2066-\\u2069]/g, "").replace(/\\s+/g, " ").trim(),
                lumber: cell("lum"),
                clay: cell("clay"),
                iron: cell("iron"),
                crop: cell("crop"),
            };
        }).filter(Boolean)"""
    )
    found = {}
    for item in raw or []:
        village_id = str(item.get("id") or "")
        if not village_id:
            continue
        figures = {key: _cell_figures(item.get(key)) for key in RESOURCE_ORDER}
        warehouse = max(figures["lumber"][1], figures["clay"][1], figures["iron"][1])
        found[village_id] = {
            "name": item.get("name") or village_id,
            "warehouse_capacity": warehouse,
            "granary_capacity": figures["crop"][1],
            "stock": {key: figures[key][0] for key in RESOURCE_ORDER},
            "production_per_hour": {key: figures[key][2] for key in RESOURCE_ORDER},
        }
    if not found:
        raise RuntimeError("resources table missing")
    return found


def read_incoming_alert(page) -> dict:
    try:
        villages = _villages(page)
    except Exception as error:
        return {"error": f"village overview missing: {error}"}
    if not villages:
        return {"error": "village overview missing"}
    records = []
    for village in villages:
        record = {"id": village["id"], "name": village["name"]}
        if village.get("attack") is False:
            record["incoming"] = []
        elif village.get("attack"):
            try:
                movements = _read_incoming(page, village)
            except Exception as error:
                record["incoming_error"] = str(error)
            else:
                if movements is None:
                    record["incoming_error"] = "rally point missing"
                else:
                    record["incoming"] = movements
        records.append(record)
    return {"villages": records}


def read_storage_alert(page) -> dict:
    try:
        stored = _read_storage_page(page)
    except Exception as error:
        return {"storage_error": str(error), "villages": [], "resources": list(RESOURCE_ORDER)}
    records = []
    for village_id, item in stored.items():
        records.append(
            {
                "id": village_id,
                "name": item["name"],
                "storage": {key: item[key] for key in item if key != "name"},
            }
        )
    return {"villages": records, "resources": list(RESOURCE_ORDER)}
