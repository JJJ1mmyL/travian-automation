# Known stable Travian handles

Verified on finals / gpack ~749.x with zh-TW UI. Re-probe after major gpack bumps.

## Login

| Control | Prefer | Avoid |
|---------|--------|-------|
| Email | `form input[name="name"]` | textbox name “Enter your email…” |
| Password | `form input[name="password"]` | “Enter your password:” |
| Submit | `form button[type="submit"]` | button name “Login” |
| Logged in | `#stockBar` | — |
| On login page | `#stockBar` absent **and** email input visible | email accessible name alone |
| Cookies | `#CybotCookiebotDialogBodyButtonDecline` / decline|reject id|class; English “Reject all” last resort | — |

Constants live in `travian/modules/login.py` (`EMAIL_INPUT`, …).

## Adventures (`#heroAdventure`)

| Control | Prefer | Avoid |
|---------|--------|-------|
| Hero at home | `.heroState i.statusHome_medium` | “currently in village” |
| Outbound / on adventure | `.heroState i.statusRunning_medium` | “on its way” |
| Start adventure | `td.button button[data-mapid]:not(.disabled)` (fallback `td.button button:not(.disabled)`) | button name “Explore” / “探索” |
| Watch video | `.videoFeatureBonusBox… .watchVideo button:not(.disabled)` | “Watch video” / “觀看影片” |
| Ready / active video | classes `watchReady`, `bonusReady` | — |
| Empty list | `td.noAdventures` | — |

Translation keys (bundle): `adventure.explore`, `videoFeature.watchVideo`, `hero.actionInVillage`.

## Build / upgrade

| Control | Prefer | Avoid |
|---------|--------|-------|
| Construct / upgrade | `.upgradeButtonsContainer button.green.build` (or `button.green:not(.videoFeatureButton)`) | `has_text` Upgrade to level / Construct building |
| 25% video build | `button.videoFeatureButton` | purple button label |
| Inventory fill affordance | `.inlineIcon.resource.transfer.fillUp` | — |
| Transfer confirm | `.resourceTransferDialog button.withText.withLoadingIndicator.green` | “Transfer selected” / “轉移所選” |
| Transfer cancel | `.dialogCancelButton` | — |
| Lack of food (gate) | `#stockBarFreeCrop` ≤ 0 → reason `"lack of food"` | matching “lack of food” inside `.upgradeBlocked` |
| Queue field vs building | `.buildingList li` → `gid` / `gN` / `typeN`; fields = gid **1–4** | English names woodcutter / clay pit / … |

## Farm list

Already mostly stable: `#rallyPointFarmList`, `data-list`, `data-slot-id`, `button.startFarmList`, `button.entry.deactivate`, `attack_won_withoutLosses_small`.
