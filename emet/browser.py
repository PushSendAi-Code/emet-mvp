"""Drive a logged-in ChatGPT / Claude web session to answer a governed prompt.

    ⚠️  READ THIS BEFORE BUILDING ON IT.

This is a DEMO connector, chosen with eyes open. It exists so Emet can produce an
answer from ChatGPT/Claude using the user's own subscription, with no API key. It is
NOT a production foundation, and the reasons are not fixable in code:

  - It automates the consumer web apps, which is against OpenAI's and Anthropic's
    terms of service.
  - Cloudflare / bot detection will challenge or block it, unpredictably.
  - The DOM selectors below break every time either site ships a UI change.
  - One browser session per user. It does not scale.

The viable version of "govern ChatGPT without an API key" is the browser EXTENSION
(extension/), which rides along where the user already is. This module is here
because it was explicitly requested as a demo of the "Emet UI drives ChatGPT" flow.
Do not put it in front of a security buyer — the buyer IS the person who bans this.

HOW LOGIN WORKS: a PERSISTENT browser profile (PROFILE_DIR). The first run opens a
real window; you log into ChatGPT/Claude by hand once (and clear any Cloudflare
check). The session cookie persists in the profile, so later runs reuse it.
"""
import os
from pathlib import Path

from .config import ROOT

PROFILE_DIR = Path(os.getenv("EMET_BROWSER_PROFILE_DIR", str(ROOT / ".browser_profile")))

# Headed locally (a human solves login + Cloudflare, watching the window); headless in
# a container, where there is no display. Set EMET_BROWSER_HEADLESS=1 in the deploy.
HEADLESS = os.getenv("EMET_BROWSER_HEADLESS", "").lower() in ("1", "true", "yes")

# Base launch flags. In headless containers Chromium won't start without relaxing the
# sandbox (no user namespaces) and moving shared memory off the tiny default /dev/shm.
# These are added ONLY in headless mode so local headed runs keep Chromium's defaults.
_LAUNCH_ARGS = ["--disable-blink-features=AutomationControlled"]
if HEADLESS:
    _LAUNCH_ARGS += ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]

# In-memory connection status per source: disconnected | connecting | connected | failed.
# A one-process demo store; it resets on restart (the underlying session persists on disk).
WEB_STATUS: dict[str, str] = {}


def _slug(source: str) -> str:
    return "claude" if "claude" in source.lower() else "chatgpt"


def _profile(source: str) -> Path:
    """Separate on-disk profile per site, so ChatGPT and Claude sessions don't collide
    (a persistent Chromium context locks its profile — one browser per profile)."""
    d = PROFILE_DIR / _slug(source)
    d.mkdir(parents=True, exist_ok=True)
    return d


def has_session(source: str) -> bool:
    """Best-effort: does the profile hold a real cookie store? Used for the status dot
    on startup without launching a browser. Not authoritative — a stale cookie may not
    still be valid — but good enough to show 'connect' vs 'connected'."""
    ck = _profile(source) / "Default" / "Cookies"
    try:
        return ck.exists() and ck.stat().st_size > 20_000
    except OSError:
        return False


def status(source: str) -> str:
    live = WEB_STATUS.get(source)
    if live:
        return live
    return "connected" if has_session(source) else "disconnected"


def login(source: str, *, timeout_s: int = 240) -> None:
    """Open a real browser window at the site's login page and wait until the user is
    signed in (the prompt box appears), then close — the session persists on disk for
    later ask_web() calls. Intended to run in a background thread; updates WEB_STATUS."""
    WEB_STATUS[source] = "connecting"
    try:
        from playwright.sync_api import TimeoutError as PWTimeout  # noqa: F401
        from playwright.sync_api import sync_playwright
    except ImportError:
        WEB_STATUS[source] = "failed"
        return
    if source not in SITES:
        WEB_STATUS[source] = "failed"
        return
    cfg = SITES[source]
    try:
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                str(_profile(source)), headless=HEADLESS,
                viewport={"width": 1280, "height": 900},
                args=_LAUNCH_ARGS,
            )
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                page.goto(cfg["url"], wait_until="domcontentloaded", timeout=30_000)
                # The prompt box only renders once you're authenticated — that is our
                # "logged in" signal. Give the human time to sign in and clear Cloudflare.
                page.wait_for_selector(cfg["input"], timeout=timeout_s * 1000)
                WEB_STATUS[source] = "connected"
                page.wait_for_timeout(800)
            finally:
                ctx.close()
    except Exception:
        WEB_STATUS[source] = "failed"

SITES = {
    "ChatGPT (web)": {
        "url": "https://chatgpt.com/",
        "input": "#prompt-textarea",
        "send": "[data-testid='send-button']",
        "answer": "[data-message-author-role='assistant']",
        "streaming": "[data-testid='stop-button']",  # present while generating
    },
    "Claude (web)": {
        "url": "https://claude.ai/new",
        "input": "div[contenteditable='true'].ProseMirror",
        "send": "[aria-label='Send message']",
        "answer": ".font-claude-message",
        "streaming": "[aria-label='Stop response']",
    },
}


class BrowserError(Exception):
    pass


def ask_web(prompt: str, source: str = "ChatGPT (web)", *, timeout_s: int = 90) -> str:
    """Type `prompt` into a logged-in session and return the assistant's answer.

    Raises BrowserError with an actionable message on login walls / timeouts, so the
    gateway can surface "log in first" instead of a stack trace.
    """
    try:
        from playwright.sync_api import TimeoutError as PWTimeout
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise BrowserError("Playwright is not installed. `pip install playwright && "
                           "playwright install chromium`.") from e

    if source not in SITES:
        raise BrowserError(f"Unknown web source: {source!r}")
    cfg = SITES[source]

    with sync_playwright() as p:
        # Headed + persistent: the human can solve login/Cloudflare once, and the
        # cookies survive in the per-source profile for subsequent calls.
        ctx = p.chromium.launch_persistent_context(
            str(_profile(source)), headless=HEADLESS,
            viewport={"width": 1280, "height": 900},
            args=_LAUNCH_ARGS,
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(cfg["url"], wait_until="domcontentloaded", timeout=30_000)

            try:
                box = page.wait_for_selector(cfg["input"], timeout=15_000)
            except PWTimeout:
                raise BrowserError(
                    f"Could not find the prompt box on {source}. You are probably "
                    f"not logged in — the window is open, log in once and retry. "
                    f"(Your session is then remembered.)")

            answers_before = page.locator(cfg["answer"]).count()
            box.click()
            page.keyboard.type(prompt)
            # Enter submits on both sites; the send button is a fallback.
            page.keyboard.press("Enter")

            # Wait for a NEW assistant message to appear, then for streaming to end.
            page.wait_for_function(
                "([sel, n]) => document.querySelectorAll(sel).length > n",
                arg=[cfg["answer"], answers_before], timeout=30_000,
            )
            try:
                page.wait_for_selector(cfg["streaming"], state="detached",
                                       timeout=timeout_s * 1000)
            except PWTimeout:
                pass  # some UIs don't show a stop button; fall through and read

            page.wait_for_timeout(600)  # let the last token settle
            answer = page.locator(cfg["answer"]).last.inner_text().strip()
            if not answer:
                raise BrowserError("Got an empty answer from the page.")
            return answer
        finally:
            ctx.close()
