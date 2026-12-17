/* ==========================================================================
   Garissa County Agentic Gemini AI Advisor (English + Af-Soomaali)
   Connects to FastAPI /api/agent (Gemini 2.5 Flash + Local Ollama fallback)
   with rich offline knowledge fallback for static GitHub Pages.
   ========================================================================== */

(function () {
  if (document.getElementById("garissa-agent-fab")) return;

  const fab = document.createElement("button");
  fab.id = "garissa-agent-fab";
  fab.className = "agent-fab";
  fab.type = "button";
  fab.innerHTML = `<img src="assets/img/garissa_logo_nav.png" alt=""> <span>Ask Garissa AI • Weydii AI</span>`;

  const drawer = document.createElement("aside");
  drawer.id = "garissa-agent-drawer";
  drawer.className = "agent-drawer";
  drawer.setAttribute("aria-label", "Garissa AI Advisor");
  drawer.innerHTML = `
    <div class="agent-head">
      <div>
        <strong style="font-size:0.95rem;">🤖 Garissa NbS AI Advisor</strong>
        <div id="agent-engine-badge" style="font-size:0.72rem;opacity:0.9;">Powered by Gemini • EN + Af-Soomaali</div>
      </div>
      <button id="agent-close" type="button" style="background:none;border:none;color:#fff;font-size:1.2rem;cursor:pointer;" aria-label="Close AI Advisor">✕</button>
    </div>
    <div class="agent-msgs" id="agent-msgs">
      <div class="agent-msg bot">
        <strong>As-salamu alaykum! Welcome to Garissa Living Shield AI.</strong>
        Ask me about where to plant trees in Garissa Town, flood &amp; heat priority zones, Prosopis (Mathenge) ground-truthing, or early warning actions.
        <span class="so-text">Soo dhawoow! I weydii halka geedaha laga beerayo Garissa, digniinta daadadka, iyo xalalka dabeecadda ku salaysan.</span>
      </div>
    </div>
    <div class="agent-prompts">
      <button type="button" data-q="Where are the best places to plant trees in Garissa Town and which Somali native species should we use?">🌳 Where to plant trees?</button>
      <button type="button" data-q="Xagee geedo laga beeri karaa Magaalada Garissa?">🇸🇴 Dhir-beeris</button>
      <button type="button" data-q="Explain the Prosopis (Mathenge) ground-truthing issue along River Tana.">🌿 Prosopis Audit</button>
      <button type="button" data-q="Which schools and hospitals are in high heat or floodplain zones?">🏫 Schools &amp; Clinics</button>
    </div>
    <form class="agent-form" id="agent-form">
      <input id="agent-input" type="text" placeholder="Ask in English or Af-Soomaali..." autocomplete="off" required>
      <button class="btn btn-primary" type="submit" style="padding:0.5rem 0.85rem;">Send</button>
    </form>`;

  document.body.appendChild(fab);
  document.body.appendChild(drawer);

  const msgs = drawer.querySelector("#agent-msgs");
  const form = drawer.querySelector("#agent-form");
  const input = drawer.querySelector("#agent-input");
  const badge = drawer.querySelector("#agent-engine-badge");
  const history = [];

  fab.addEventListener("click", () => {
    drawer.classList.toggle("open");
    if (drawer.classList.contains("open")) input.focus();
  });
  drawer.querySelector("#agent-close").addEventListener("click", () => drawer.classList.remove("open"));

  // Check backend status
  fetch("/api/status").then((r) => r.json()).then((st) => {
    if (st.gemini_configured) badge.textContent = "🟢 Live Gemini Agent • Grounded in Final 2026 Data";
    else if (st.ollama_available) badge.textContent = "🟢 Local Sovereign Ollama • Offline Ready";
  }).catch(() => {
    badge.textContent = "📘 Static Knowledge Mode (Run server.py for Live Gemini)";
  });

  function addMsg(text, who) {
    const div = document.createElement("div");
    div.className = "agent-msg " + who;
    div.textContent = text;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
    return div;
  }

  function offlineAnswer(q) {
    const s = q.toLowerCase();
    if (s.includes("tree") || s.includes("plant") || s.includes("dhir") || s.includes("geed")) {
      return (
        "🌳 Garissa Town Tree-Planting Summary (Final 2026 Data):\n" +
        "• 12 priority zones covering 90.93 ha (target: 27,279 seedlings) in Central, West, South & North Garissa.\n" +
        "• Top NbS family: Open Green Spaces (608–796 ha across MCA scenarios).\n" +
        "• Best native species: Acacia tortilis (Qudhac), Azadirachta indica (Geed Hindi/Neem), Tamarindus indica (Raqay), Ziziphus mauritiana (Gob), Moringa.\n" +
        "• Af-Soomaali: Waxaa la aqoonsaday 12 goobood (90.9 ha) oo laga beeri karo 27,279 geed oo adkaysi u leh abaarta (Qudhac, Geed Hindi, Raqay, Gob). Booqo bogga 'Tree Planting' si aad u degsato qorshaha PDF."
      );
    }
    if (s.includes("prosopis") || s.includes("mathenge") || s.includes("yuhuud")) {
      return (
        "🌿 Prosopis juliflora (Mathenge / Geed-yuhuud) Ground-Truthing:\n" +
        "• 66.02 ha (51.3%) of urban protection pixels lie within 500m of River Tana & waterways.\n" +
        "• Optical satellite NDVI mistakes invasive Mathenge thickets for native woodland.\n" +
        "• Action: Field-verify before declaring protection; selectively uproot Mathenge and replant native Acacia elatior & Doum Palm (Baar)."
      );
    }
    if (s.includes("school") || s.includes("hospital") || s.includes("clinic") || s.includes("building")) {
      return (
        "🏫 Ground-Truthing & Institutional Exposure:\n" +
        "• 6,769 urban buildings audited (EPSG:32737 repaired); 928 (13.7%) lie in the 1,500-yr fluvial floodplain.\n" +
        "• 24 urban/peri-urban schools & 12 health facilities analyzed: 6 schools & 2 health facilities are in High/Very High Heat Stress zones; 3 schools & 2 clinics sit inside the floodplain."
      );
    }
    return (
      "🛡️ Garissa County Final NBSOS Summary (Dec 2026):\n" +
      "• Urban AOI: 91.6 km² | Catchment AOI: 9,822.1 km²\n" +
      "• Urban NbS Creation: 1,032.8 ha (Open Green Spaces 59%–78%, Bioretention up to 25%, River Renaturation 12%)\n" +
      "• River Floodplain Protection: 979.7 ha (~980 ha) | Catchment River Renaturation: 17,772.3 ha.\n" +
      "Af-Soomaali: Xogtan waxaa iska leh Dawladda Hoose ee Gobolka Garissa (Directorate of ICT & GIS)."
    );
  }

  async function sendQuestion(text) {
    addMsg(text, "user");
    history.push({ role: "user", content: text });
    const thinking = addMsg("Thinking with Garissa spatial data...", "bot");
    const lang = (window.GarissaPortal && window.GarissaPortal.getLangMode()) || "bi";
    try {
      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, lang, history: history.slice(-6) }),
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      thinking.textContent = data.reply;
      history.push({ role: "assistant", content: data.reply });
    } catch {
      thinking.textContent = offlineAnswer(text);
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = input.value.trim();
    if (!val) return;
    input.value = "";
    sendQuestion(val);
  });

  drawer.querySelectorAll(".agent-prompts button").forEach((b) => {
    b.addEventListener("click", () => sendQuestion(b.dataset.q));
  });
})();
