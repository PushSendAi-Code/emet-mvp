// Service worker: does the fetch to Emet, so the content script isn't blocked by
// chatgpt.com / claude.ai page CSP. Content script -> here -> Emet -> back.

const EMET = "http://localhost:8000";

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "verify") {
    fetch(`${EMET}/api/verify-external`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(msg.payload),
    })
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true; // keep the message channel open for the async response
  }
  if (msg.type === "ping") {
    fetch(`${EMET}/health`)
      .then((r) => sendResponse({ ok: r.ok }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }
});
