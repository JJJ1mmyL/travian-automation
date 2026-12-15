"""Village overview plus each village's rally-point incoming list."""

import random
import re
import time
from urllib.parse import urljoin

from travian.browser import WAIT_FOR_TIMEOUT_MS
from travian.modules.resources import clean_text, read_resource_page
from travian.paths import BUILDING, VILLAGE_OVERVIEW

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
            if (att && att.querySelector("span.none")) attack = false;
            else if (att && att.querySelector("a, img, svg")) attack = true;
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


def _read_storage(page, village: dict) -> dict | None:
    _pause()
    data = read_resource_page(page, newdid=int(village["id"]))
    return {
        "warehouse_capacity": data["warehouse_capacity"],
        "granary_capacity": data["granary_capacity"],
        "stock": data["stock"],
        "production_per_hour": data["production_per_hour"],
    }


def read_overview(page, *, incoming: bool, storage: bool) -> dict:
    try:
        villages = _villages(page)
    except Exception as error:
        return {"error": f"village overview missing: {error}"}
    if not villages:
        return {"error": "village overview missing"}
    records = []
    for index, village in enumerate(villages):
        if index:
            _pause()
        record = {"id": village["id"], "name": village["name"]}
        if incoming and village.get("attack") is False:
            record["incoming"] = []
        elif incoming and village.get("attack"):
            try:
                movements = _read_incoming(page, village)
            except Exception as error:
                record["incoming_error"] = str(error)
            else:
                if movements is None:
                    record["incoming_error"] = "rally point missing"
                else:
                    record["incoming"] = movements
        if storage:
            try:
                record["storage"] = _read_storage(page, village)
            except Exception as error:
                record["storage_error"] = str(error)
        records.append(record)
    return {"villages": records, "resources": list(RESOURCE_ORDER)}
