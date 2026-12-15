---
name: travian-dom
description: >-
  Probe and fix Travian Camoufox selectors so clicks stay locale-agnostic.
  Use when a game button/UI stopped working, the user says the button updated,
  explore adventure/build/login/farm-list DOM, or zh-TW/Chinese vs English UI
  breaks get_by_role/has_text matching.
---

# Travian DOM

Prefer **stable handles** (CSS class, `data-*`, `gid`, status icons) over accessible names or visible copy. Game UI language changes; Travian’s markup keys usually do not.

## Steps

1. **Reproduce on Camoufox** — Drive the page with `travian/browser.py` + login (`PYTHONPATH=. uv run python …`). Do not rely on playwright-cli for game pages: CDN often ORB/403. If agent Shell SIGABRTs Camoufox, run the same probe in the user’s terminal (same env as `bot.py`).
   - Done when: you have a live URL and can evaluate the DOM.

2. **Dump candidates** — On the failing control, collect `class`, `data-*`, `id`, nearby wrappers (`#heroAdventure`, `.upgradeButtonsContainer`, `.resourceTransferDialog`, `.buildingList`). Prefer attributes that appear in gpack React (`data-mapid`, `statusHome_medium`, `videoFeatureButton`) over `innerText`.
   - Done when: you can name one locale-stable selector that uniquely targets the control.

3. **Confirm via gpack if unsure** — From the logged-in page, `fetch` `cdn.legends.travian.com/gpack/…/js/bundle/main.js` and search for `Le("…")` keys / `className:"…"` around the feature (e.g. `adventure.explore`, `hero.resourceTransferButtonSelected`). Do not curl the CDN from bare Shell (403).
   - Done when: the chosen selector matches markup the bundle actually renders.

4. **Patch fail-closed** — Update `travian/modules/` only. Keep bot-internal reason strings English (`"lack of food"`, `"hero is not in the village"`). Do not match localized `.upgradeBlocked` / button labels to gate logic. No second-guess selector loops.
   - Done when: module uses the stable selector and English-only `get_by_role(name=…)` / `has_text` for that control is gone.

5. **Smoke** — Camoufox: login → open the page → assert the locator `count() >= 1` (and not disabled when it should act). Telegram copy may stay Chinese/English from the page; that is fine.
   - Done when: smoke prints the live (possibly non-English) label but clicked via the stable selector.

## Rules

- Camoufox only for game automation (see project rule). One page, one action.
- Telegram menus stay owner English — out of scope.
- Farm-list interval `(\d+)\s*mins?` is owner naming, not Travian UI locale.
- When free-crop / hero-home gates need a phrase, derive from `#stockBarFreeCrop` / `i.statusHome_medium` and emit a **bot reason code**, do not parse translated sentences.

## Known stable handles

See [selectors.md](selectors.md) when fixing adventure, login, build, or transfer clicks.
