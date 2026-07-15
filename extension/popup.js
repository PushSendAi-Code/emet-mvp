chrome.runtime.sendMessage({ type: "ping" }, (res) => {
  const dot = document.getElementById("dot");
  const msg = document.getElementById("msg");
  if (res && res.ok) {
    dot.style.background = "#2dd4bf";
    msg.textContent = "Connected to Emet";
  } else {
    dot.style.background = "#f4635e";
    msg.textContent = "Emet not running (localhost:8000)";
  }
});
