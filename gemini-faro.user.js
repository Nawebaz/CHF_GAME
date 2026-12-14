// ==UserScript==
// @name         Faro · Gemini
// @namespace    faro
// @version      1.0
// @description  Avisa a Faro (en tu PC) de cuándo Gemini está trabajando en la web y en qué conversación; en la nave sale su personaje.
// @match        https://gemini.google.com/*
// @grant        GM_xmlhttpRequest
// @connect      192.168.18.108
// @connect      iceland
// @connect      *
// @updateURL    https://raw.githubusercontent.com/Nawebaz/CHF_GAME/faro-buzon/gemini-faro.user.js
// @downloadURL  https://raw.githubusercontent.com/Nawebaz/CHF_GAME/faro-buzon/gemini-faro.user.js
// ==/UserScript==
(function () {
  // Igual que el de ChatGPT: en casa responde la IP local; fuera, el nombre de Tailscale. Se prueba por orden y se recuerda el que funciona.
  const FAROS = ["http://iceland:8787", "http://192.168.18.108:8787"];
  let FARO = FAROS[0];
  let last = "", beat = 0;
  // Mientras responde, Gemini cambia «Enviar» por «Detener respuesta» (y pinta el icono «stop»).
  const busy = () => !!document.querySelector('button[aria-label*="Stop" i], button[aria-label*="Detener" i], button.stop, [data-mat-icon-name="stop"], mat-icon[fonticon="stop"]');
  const mode = () => /deep research|investigaci[oó]n/i.test(document.body.innerText.slice(-4000)) ? "web" : /imagen|image|canvas/i.test((document.querySelector("model-response:last-of-type") || {}).innerText || "") ? "image" : "think";
  function send(r) {
    const tryAt = i => GM_xmlhttpRequest({ method: "POST", url: FAROS[i] + "/api/report", headers: { "Content-Type": "application/json" }, data: JSON.stringify(r), timeout: 4000,
      onload: x => { if (x.status < 400) FARO = FAROS[i]; else if (i + 1 < FAROS.length) tryAt(i + 1); },
      onerror: () => { if (i + 1 < FAROS.length) tryAt(i + 1); }, ontimeout: () => { if (i + 1 < FAROS.length) tryAt(i + 1); } });
    tryAt(Math.max(0, FAROS.indexOf(FARO)));
  }
  setInterval(() => {
    const b = busy(), title = document.title.replace(/\s*[-|·]\s*(Google\s+)?Gemini\s*$/i, "").trim() || "Gemini";
    const r = { id: "gemini-web", kind: "agent", name: "Gemini", brand: "gemini", cloud: true, ttl: 600,
      state: b ? "run" : "ok", action: b ? mode() : null,
      task: (b ? "responde · " : "") + title.slice(0, 60) };
    const k = JSON.stringify([r.state, r.task]);
    if (k !== last || Date.now() - beat > 60000) { send(r); last = k; beat = Date.now(); }
  }, 3000);
})();
