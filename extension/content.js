// Emet content script. Runs on chatgpt.com and claude.ai.
//
// Honest scope: this reads the latest question+answer OFF THE PAGE and sends it to
// Emet to govern and verify. It does NOT intercept the submit, so it records and
// warns; it does not prevent a paste from reaching the model. Blocking-before-send
// is a harder step (submit interception + streaming) and is deliberately not in
// this POC. The DOM selectors below are brittle by nature — the web apps change
// their markup, and this will need maintenance. That fragility is exactly why the
// research called the extension a surface, not a moat.

const SITE = location.host.includes("claude.ai") ? "Claude (web)" : "ChatGPT (web)";

// --- read the last exchange from the DOM -----------------------------------
function lastExchange() {
  if (SITE === "Claude (web)") {
    const humans = [...document.querySelectorAll('[data-testid="user-message"]')];
    const bots = [...document.querySelectorAll(".font-claude-message, [data-testid='assistant-message']")];
    return {
      q: humans.at(-1)?.innerText?.trim() || "",
      a: bots.at(-1)?.innerText?.trim() || "",
    };
  }
  // ChatGPT: messages carry data-message-author-role
  const nodes = [...document.querySelectorAll("[data-message-author-role]")];
  const lastUser = nodes.filter((n) => n.getAttribute("data-message-author-role") === "user").at(-1);
  const lastBot = nodes.filter((n) => n.getAttribute("data-message-author-role") === "assistant").at(-1);
  return { q: lastUser?.innerText?.trim() || "", a: lastBot?.innerText?.trim() || "" };
}

// --- the floating panel -----------------------------------------------------
const panel = document.createElement("div");
panel.id = "emet-panel";
panel.innerHTML = `
  <div id="emet-head">
    <span id="emet-logo">✓</span> <b>EMET</b>
    <span id="emet-conn" title="Emet connection">•</span>
    <span id="emet-close">×</span>
  </div>
  <div id="emet-body">
    <button id="emet-verify">Verify last answer</button>
    <div id="emet-result"></div>
  </div>`;
document.documentElement.appendChild(panel);

const fab = document.createElement("div");
fab.id = "emet-fab";
fab.textContent = "✓";
fab.title = "Emet — verify this answer";
document.documentElement.appendChild(fab);

fab.onclick = () => panel.classList.add("open");
panel.querySelector("#emet-close").onclick = () => panel.classList.remove("open");

// connection dot
chrome.runtime.sendMessage({ type: "ping" }, (res) => {
  const dot = panel.querySelector("#emet-conn");
  const ok = res && res.ok;
  dot.style.color = ok ? "#2dd4bf" : "#f4635e";
  dot.title = ok ? "Connected to Emet" : "Emet not reachable at localhost:8000";
});

const bandColors = {
  Verified: "#2dd4bf", Partial: "#e8a33d",
  Unsupported: "#f4635e", "No source": "#7d8ba3",
};

panel.querySelector("#emet-verify").onclick = () => {
  const { q, a } = lastExchange();
  const out = panel.querySelector("#emet-result");
  if (!q || !a) {
    out.innerHTML = `<div class="emet-note">Couldn't read a question/answer pair off the page.
      Ask something first, then verify.</div>`;
    return;
  }
  out.innerHTML = `<div class="emet-note">Governing &amp; verifying…</div>`;

  chrome.runtime.sendMessage(
    { type: "verify", payload: { question: q, answer: a, source: SITE } },
    (res) => {
      if (!res || !res.ok) {
        out.innerHTML = `<div class="emet-note" style="color:#f4635e">
          Couldn't reach Emet at localhost:8000. Is the server running?</div>`;
        return;
      }
      const d = res.data;
      const color = bandColors[d.band] || "#7d8ba3";
      const pii = (d.redactions || []).map((x) => `${x.entity}×${x.count}`).join(" ");

      let html = `<div class="emet-band" style="background:${color}22;color:${color};border-color:${color}55">
          ${d.band || "—"}${d.truth_score ? " · " + d.truth_score : ""}</div>`;

      if (pii) {
        html += `<div class="emet-warn">⚠ Your prompt sent ${pii} to ${SITE}.
          Recorded as an exposure event.</div>`;
      }
      if (!d.verifiable) {
        html += `<div class="emet-note">${d.note || "No approved source to verify against."}</div>`;
      }
      if (d.claims && d.claims.length) {
        html += `<div class="emet-h">Claims checked against your sources</div>`;
        html += d.claims
          .map(
            (c) => `<div class="emet-claim">
              <span class="emet-v emet-${c.verdict}">${c.verdict.replace("_", " ")}</span>
              <span>${c.claim.slice(0, 120)}</span></div>`
          )
          .join("");
      }
      if (d.sources && d.sources.length) {
        const docs = [...new Set(d.sources.map((s) => s.doc))];
        html += `<div class="emet-note">Sources: ${docs.join(", ")}</div>`;
      }
      html += `<a class="emet-link" href="http://localhost:8000" target="_blank">
        Open evidence #${d.id} →</a>`;
      out.innerHTML = html;
    }
  );
};
