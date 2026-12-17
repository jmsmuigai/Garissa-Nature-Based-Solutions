/* ==========================================================================
   County Government of Garissa — Shared Portal Shell, Theme & Bilingual Engine
   Directorate of ICT and GIS (james.mukoma@garissa.go.ke)
   ========================================================================== */

(function () {
  const NAV_ITEMS = [
    { href: "index.html", en: "Home", so: "Bogga Hore" },
    { href: "map.html", en: "GIS Atlas", so: "Khariidadda GIS" },
    { href: "analytics.html", en: "Data Analysis", so: "Falanqaynta Xogta" },
    { href: "tree-planting.html", en: "Tree Planting", so: "Dhir-Beerista" },
    { href: "elnino.html", en: "Early Warning", so: "Digniinta Hore" },
    { href: "nbs-plan.html", en: "NbS Roadmap", so: "Qorshaha NbS" },
    { href: "community.html", en: "Community", so: "Bulshada" },
    { href: "floods.html", en: "Floods", so: "Daadadka" },
    { href: "about.html", en: "About & Credits", so: "Ku Saabsan" },
  ];

  const currentPage = (location.pathname.split("/").pop() || "index.html").toLowerCase();

  // ---------------- THEME MANAGEMENT (Modern Web Guidance) ----------------
  function getStoredTheme() {
    try { return localStorage.getItem("color-scheme"); } catch { return null; }
  }
  function getEffectiveTheme() {
    const stored = getStoredTheme();
    if (stored === "dark" || stored === "light") return stored;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function applyTheme(val) {
    const meta = document.querySelector('meta[name="color-scheme"]');
    if (meta) meta.content = val || "light dark";
    if (val === "dark" || val === "light") {
      document.documentElement.setAttribute("data-theme", val);
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) {
      const eff = getEffectiveTheme();
      btn.textContent = eff === "dark" ? "☀️ Light" : "🌙 Dark";
      btn.setAttribute("aria-label", eff === "dark" ? "Switch to light theme" : "Switch to dark theme");
    }
  }
  function toggleTheme() {
    const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const eff = getEffectiveTheme();
    const target = eff === "dark" ? "light" : "dark";
    const sysName = sysDark ? "dark" : "light";
    try {
      if (target === sysName) {
        localStorage.removeItem("color-scheme");
        applyTheme(null);
      } else {
        localStorage.setItem("color-scheme", target);
        applyTheme(target);
      }
    } catch {
      applyTheme(target);
    }
  }

  // ---------------- BILINGUAL ENGINE (EN+SO / EN / SO) ----------------
  function getLangMode() {
    try { return localStorage.getItem("garissa-lang-mode") || "bi"; } catch { return "bi"; }
  }
  function applyLangMode(mode) {
    document.body.classList.remove("lang-bi", "lang-en", "lang-so");
    document.body.classList.add("lang-" + mode);
    try { localStorage.setItem("garissa-lang-mode", mode); } catch {}
    const sel = document.getElementById("lang-mode-select");
    if (sel) sel.value = mode;
    // Update nav labels cleanly
    document.querySelectorAll(".nav-links a[data-en]").forEach((a) => {
      if (mode === "so") a.textContent = a.dataset.so;
      else a.textContent = a.dataset.en;
    });
    window.dispatchEvent(new CustomEvent("garissa:langchange", { detail: { mode } }));
  }

  // ---------------- SHARED HEADER & FOOTER INJECTION ----------------
  function mountShell() {
    const headerHost = document.getElementById("site-header");
    if (headerHost) {
      const navHtml = NAV_ITEMS.map((item) => {
        const isCurr = currentPage === item.href || (currentPage === "" && item.href === "index.html");
        return `<li><a href="${item.href}" data-en="${item.en}" data-so="${item.so}" ${isCurr ? 'aria-current="page"' : ""}>${item.en}</a></li>`;
      }).join("");

      headerHost.innerHTML = `
        <div class="topbar">
          <div class="container topbar-inner">
            <span>🛡️ <strong>County Government of Garissa</strong> — Nature-Based Solutions &amp; Community Early Warning Portal <span class="so-pill" style="background:rgba(255,255,255,0.16);color:#fff;border-color:rgba(255,255,255,0.3);">Af-Soomaali + English</span></span>
            <span><a href="tree-planting.html">🌳 Tree-Planting Action Plan</a> &nbsp;•&nbsp; <a href="assets/reports/Garissa_NBSOS_Final_Data_Analysis_Report.pdf" download>📄 Download Final PDF</a></span>
          </div>
        </div>
        <header class="site-header">
          <div class="container header-inner">
            <a class="brand-link" href="index.html">
              <img class="brand-logo" src="assets/img/garissa_logo_nav.png" alt="County Government of Garissa 3D Crest" width="46" height="46">
              <div>
                <div class="brand-title">Garissa Living Shield</div>
                <span class="brand-sub">County Government of Garissa • NBSOS</span>
              </div>
            </a>
            <nav aria-label="Primary Navigation">
              <ul class="nav-links" id="primary-nav">${navHtml}</ul>
            </nav>
            <div class="header-controls">
              <select id="lang-mode-select" class="ctrl-btn" aria-label="Language display mode">
                <option value="bi">🌍 EN + SO</option>
                <option value="en">🇬🇧 English</option>
                <option value="so">🇸🇴 Soomaali</option>
              </select>
              <button id="theme-toggle-btn" class="ctrl-btn" type="button">🌙 Dark</button>
              <button id="menu-toggle-btn" class="ctrl-btn menu-toggle" type="button" aria-expanded="false" aria-controls="primary-nav">☰ Menu</button>
            </div>
          </div>
        </header>`;

      document.getElementById("theme-toggle-btn").addEventListener("click", toggleTheme);
      document.getElementById("lang-mode-select").addEventListener("change", (e) => applyLangMode(e.target.value));
      const mBtn = document.getElementById("menu-toggle-btn");
      const navUl = document.getElementById("primary-nav");
      mBtn.addEventListener("click", () => {
        const open = navUl.classList.toggle("open");
        mBtn.setAttribute("aria-expanded", String(open));
      });
    }

    const footerHost = document.getElementById("site-footer");
    if (footerHost) {
      footerHost.innerHTML = `
        <footer class="site-footer">
          <div class="container">
            <div class="footer-grid">
              <div>
                <div style="display:flex;align-items:center;gap:0.75rem;margin-block-end:0.75rem;">
                  <img src="assets/img/garissa_logo_nav.png" alt="County Government of Garissa" width="52" height="52">
                  <div>
                    <strong style="color:var(--brand);font-family:'Fraunces',serif;font-size:1.08rem;">County Government of Garissa</strong>
                    <div style="font-size:0.82rem;color:var(--muted);">Nature-Based Solutions &amp; Community Early Warning Portal</div>
                  </div>
                </div>
                <p style="font-size:0.86rem;color:var(--muted);margin:0;">
                  Equipping the people of Garissa with knowledge, practical skills, and spatial tools to understand Nature-Based Solutions, interpret early warning information, and lead timely community action before disasters occur.
                  <span class="so-text">Waxay bulshada Garissa ku qalabaysaa aqoonta, xirfadaha iyo qalabka Xalalka Dabeecadda ku Salaysan iyo Digniinta Hore.</span>
                </p>
              </div>
              <div>
                <h4 style="margin-block-end:0.6rem;font-size:0.95rem;">Explore Portal / Sahami</h4>
                <ul style="list-style:none;padding:0;margin:0;display:grid;gap:0.35rem;font-size:0.86rem;">
                  <li><a href="map.html">Interactive GIS Atlas (Checkbox Layers)</a></li>
                  <li><a href="analytics.html">Final Data Analysis &amp; Ground-Truthing</a></li>
                  <li><a href="tree-planting.html">Where to Plant Trees in Garissa Town</a></li>
                  <li><a href="elnino.html">Early Warning &amp; Seven Forks Watch</a></li>
                  <li><a href="community.html">Community Handbook (EN + Af-Soomaali)</a></li>
                </ul>
              </div>
              <div>
                <h4 style="margin-block-end:0.6rem;font-size:0.95rem;">Reports &amp; Open Science</h4>
                <ul style="list-style:none;padding:0;margin:0;display:grid;gap:0.35rem;font-size:0.86rem;">
                  <li><a href="assets/reports/Garissa_NBSOS_Final_Data_Analysis_Report.pdf" download>📄 Final Data Analysis Report (PDF)</a></li>
                  <li><a href="assets/reports/Garissa_Town_Tree_Planting_Action_Plan.pdf" download>🌳 Tree-Planting Action Plan (PDF)</a></li>
                  <li><a href="open-science.html">QGIS Console, GEE &amp; Colab Notebook</a></li>
                  <li><a href="gallery.html">Field Photo &amp; Map Gallery</a></li>
                  <li><a href="about.html#acknowledgements">Technical Acknowledgements</a></li>
                </ul>
              </div>
            </div>
            <div class="footer-bottom">
              <div class="footer-attribution">
                This system and data analysis has been done by the Directorate of ICT and GIS, County Government of Garissa.
                Any feedback to be sent to <a href="mailto:james.mukoma@garissa.go.ke">james.mukoma@garissa.go.ke</a>.
              </div>
              <div>© 2026 County Government of Garissa • Owned &amp; Operated by Garissa County</div>
            </div>
          </div>
        </footer>`;
    }

    applyTheme(getStoredTheme());
    applyLangMode(getLangMode());

    // Inject Agentic Gemini Assistant script once
    if (!document.querySelector('script[src*="chatbot.js"]')) {
      const sc = document.createElement("script");
      sc.src = "js/chatbot.js";
      sc.defer = true;
      document.body.appendChild(sc);
    }
  }

  window.addEventListener("storage", (e) => {
    if (e.key === "color-scheme") applyTheme(getStoredTheme());
  });
  window.GarissaPortal = { applyLangMode, getLangMode, toggleTheme };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountShell);
  } else {
    mountShell();
  }
})();
