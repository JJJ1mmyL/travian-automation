"""Canonical Travian Legends game paths (post-/building routing)."""

from urllib.parse import urlencode

from travian.config import SERVER

_BASE = SERVER.rstrip("/")

RESOURCES = f"{_BASE}/resources"
VILLAGE = f"{_BASE}/village"
BUILDING = f"{_BASE}/building"
ADVENTURES = f"{_BASE}/hero/adventures"
FARM_LIST = f"{_BASE}/building?id=16&tt=99"
VILLAGE_OVERVIEW = f"{_BASE}/village/statistics"
VILLAGE_RESOURCES = f"{_BASE}/village/statistics/resources"

# Back-compat aliases used across modules.
DORF1 = RESOURCES
DORF2 = VILLAGE
BUILD_PAGE = BUILDING


def building(
    *,
    id: int | None = None,
    gid: int | None = None,
    tt: int | None = None,
    t: int | None = None,
    category: int | None = None,
    newdid: int | None = None,
) -> str:
    """Build a `/building` URL. `gid` is accepted as an alias for `id` (new routing)."""
    params: dict[str, int] = {}
    building_id = id if id is not None else gid
    if building_id is not None:
        params["id"] = int(building_id)
    if tt is not None:
        params["tt"] = int(tt)
    if t is not None:
        params["t"] = int(t)
    if category is not None:
        params["category"] = int(category)
    if newdid is not None:
        params["newdid"] = int(newdid)
    if not params:
        return BUILDING
    return f"{BUILDING}?{urlencode(params)}"


def tasks(tab: str) -> str:
    return f"{_BASE}/tasks?t={tab}"


def on_village(url: str) -> bool:
    """True on resource fields or village center (old dorf1/dorf2)."""
    path = (url or "").split("?", 1)[0]
    return path.rstrip("/").endswith("/resources") or path.rstrip("/").endswith("/village")


def on_building(url: str) -> bool:
    path = (url or "").split("?", 1)[0]
    return path.rstrip("/").endswith("/building")
