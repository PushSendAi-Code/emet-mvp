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
from pathlib import Path

from .config import ROOT

PROFILE_DIR = ROOT / ".browser_profile"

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
    PROFILE_DIR.mkdir(exist_ok=True)

    with sync_playwright() as p:
        # Headed + persistent: the human can solve login/Cloudflare once, and the
        # cookies survive in PROFILE_DIR for subsequent calls.
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE_DIR), headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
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
