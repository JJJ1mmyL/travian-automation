from travian.browser import WAIT_FOR_TIMEOUT_MS
from travian.config import EMAIL, PASSWORD, SERVER

name = "login"

# Locale-stable login fields (accessible names / placeholders are translated).
EMAIL_INPUT = 'form input[name="name"]'
PASSWORD_INPUT = 'form input[name="password"]'
LOGIN_SUBMIT = 'form button[type="submit"]'


def dismiss_cookies(page) -> None:
    # CMP labels are localized; try stable decline controls, then fail closed.
    for selector in (
        "#CybotCookiebotDialogBodyButtonDecline",
        "button[id*='decline' i]",
        "button[id*='reject' i]",
        "button[class*='decline' i]",
        "button[class*='reject' i]",
    ):
        try:
            button = page.locator(selector).first
            if button.count() and button.is_visible():
                button.click(timeout=2000)
                return
        except Exception:
            continue
    try:
        page.get_by_role("button", name="Reject all").click(timeout=1500)
    except Exception:
        return


def login(page) -> dict:
    page.goto(SERVER, wait_until="domcontentloaded")
    email = page.locator(EMAIL_INPUT)
    stock = page.locator("#stockBar")
    email.or_(stock).wait_for(timeout=WAIT_FOR_TIMEOUT_MS)
    if not stock.is_visible():
        email.fill(EMAIL)
        page.locator(PASSWORD_INPUT).fill(PASSWORD)
        page.locator(LOGIN_SUBMIT).click()
        stock.wait_for(timeout=WAIT_FOR_TIMEOUT_MS)
    dismiss_cookies(page)
    return {"url": page.url}
