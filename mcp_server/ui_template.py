"""
Clean German Web UI ("ImmoScope BW Investor Cockpit") for live pitch demonstrations.
Connects to n8n Webhook (when active) or directly to the MCP + RAG Agent API.
"""

INDEX_HTML = """<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ImmoScope BW – KI-Standort- & Exposé-Planer (daten.bw)</title>
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --accent: #38bdf8;
      --accent2: #22c55e;
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.55;
    }
    header {
      border-bottom: 1px solid var(--border); padding: 1rem 2rem;
      display: flex; justify-content: space-between; align-items: center;
      background: rgba(15, 23, 42, 0.9);
    }
    .brand { display: flex; align-items: center; gap: 0.75rem; }
    .badge {
      background: rgba(56, 189, 248, 0.15); color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 0.2rem 0.65rem; border-radius: 999px; font-size: 0.78rem; font-weight: 600;
    }
    main {
      max-width: 1260px; margin: 1.5rem auto; padding: 0 1.5rem;
      display: grid; grid-template-columns: 390px 1fr; gap: 1.5rem;
    }
    @media (max-width: 960px) { main { grid-template-columns: 1fr; } }
    .panel {
      background: var(--card); border: 1px solid var(--border);
      border-radius: 14px; padding: 1.25rem;
    }
    h1 { font-size: 1.2rem; margin: 0; }
    h2 { font-size: 1.02rem; margin-top: 0; color: var(--accent); }
    label { display: block; font-size: 0.85rem; color: var(--muted); margin: 0.85rem 0 0.35rem; }
    select, textarea, input {
      width: 100%; background: #0b1220; color: var(--text);
      border: 1px solid var(--border); border-radius: 8px;
      padding: 0.65rem 0.75rem; font-size: 0.92rem; font-family: inherit;
    }
    textarea { min-height: 105px; resize: vertical; }
    button.primary {
      margin-top: 1rem; width: 100%; padding: 0.78rem 1rem;
      background: linear-gradient(135deg, #0284c7, #2563eb);
      color: white; border: none; border-radius: 8px;
      font-weight: 600; font-size: 0.95rem; cursor: pointer;
    }
    button.primary:hover { filter: brightness(1.08); }
    button.primary:disabled { opacity: 0.6; cursor: wait; }
    .preset-btn {
      display: block; width: 100%; text-align: left; margin-top: 0.45rem;
      background: #0b1220; color: #cbd5e1; border: 1px solid var(--border);
      padding: 0.5rem 0.65rem; border-radius: 7px; font-size: 0.8rem; cursor: pointer;
    }
    .preset-btn:hover { border-color: var(--accent); color: white; }
    .meta-bar {
      display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1rem;
      padding-bottom: 0.75rem; border-bottom: 1px solid var(--border);
    }
    .pill {
      background: #0b1220; border: 1px solid var(--border);
      padding: 0.25rem 0.6rem; border-radius: 6px; font-size: 0.8rem; color: #cbd5e1;
    }
    .pill.score { border-color: var(--accent2); color: #86efac; font-weight: 700; }
    #report-output h1 { font-size: 1.35rem; color: #fff; margin-bottom: 0.5rem; }
    #report-output h2 { font-size: 1.08rem; color: var(--accent); margin-top: 1.3rem; border-bottom: 1px solid var(--border); padding-bottom: 0.25rem; }
    #report-output table { width: 100%; border-collapse: collapse; margin: 0.8rem 0; font-size: 0.85rem; }
    #report-output th, #report-output td { border: 1px solid var(--border); padding: 0.45rem 0.6rem; text-align: left; }
    #report-output th { background: #0b1220; color: var(--accent); }
    #report-output code { background: #0b1220; color: #7dd3fc; padding: 0.12rem 0.35rem; border-radius: 4px; font-size: 0.82rem; }
    #report-output blockquote { border-left: 3px solid var(--accent); margin: 0.8rem 0; padding-left: 0.85rem; color: var(--muted); }
    .status-links a { color: var(--accent); text-decoration: none; font-size: 0.84rem; margin-left: 1rem; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>🏢 ImmoScope BW</h1>
      <span class="badge">daten.bw + MobiData BW + MCP + Skills + pgvector RAG</span>
    </div>
    <div class="status-links">
      <a href="http://localhost:5678" target="_blank">⚡ n8n Workflows (:5678)</a>
      <a href="/api/health" target="_blank">🩺 System-Status</a>
      <a href="/api/saved-briefings" target="_blank">📁 Gespeicherte Exposés</a>
      <a href="/api/watchlists" target="_blank">📊 Watchlists</a>
    </div>
  </header>

  <main>
    <section class="panel">
      <h2>Standort- & Portfolio-Anfrage</h2>
      <label for="persona">Zielgruppe / Investor-Rolle</label>
      <select id="persona">
        <option value="Immobilienfonds">Immobilienfonds / Institutioneller Investor</option>
        <option value="Gewerbemakler">Gewerbe- & Wohnmakler (Kunden-Exposé)</option>
        <option value="Privatanleger">Privater Kapitalanleger</option>
      </select>

      <label for="mode">Ausführungsweg</label>
      <select id="mode">
        <option value="auto">n8n Webhook → MCP + RAG (mit Auto-Fallback)</option>
        <option value="direct">Direkt über MCP + Agent Server</option>
      </select>

      <label for="query">Stadt, Adresse oder Portfolio-Vergleich in BW</label>
      <textarea id="query">Erstelle ein Standort-Exposé für eine 2-Zimmer-Wohnung in der Bahnhofstraße 10, 75172 Pforzheim.</textarea>

      <button class="primary" id="run-btn" onclick="runBriefing()">🚀 Quellenbasiertes Briefing erstellen</button>

      <label style="margin-top: 1.2rem;">Live-Demo Schnellwahl (inkl. Hard Cases)</label>
      <button class="preset-btn" onclick="setPreset('Privatanleger', 'Erstelle ein Standort-Exposé für eine 2-Zimmer-Wohnung in der Bahnhofstraße 10, 75172 Pforzheim.')">
        📍 Case 1 (Einzeladresse): Bahnhofstraße 10, Pforzheim
      </button>
      <button class="preset-btn" onclick="setPreset('Immobilienfonds', 'Vergleiche Pforzheim, Karlsruhe und Heilbronn für den Aufbau eines Wohnimmobilien-Portfolios und speichere die Watchlist.')">
        📊 Case 2 (Portfolio + Write-Tool): Pforzheim vs. Karlsruhe vs. Heilbronn
      </button>
      <button class="preset-btn" onclick="setPreset('Immobilienfonds', 'Können wir bei einem Mehrfamilienhaus-Neubau in Karlsruhe direkt an einer Straßenbahnhaltestelle Kfz-Stellplätze nach Landesbauordnung BW einsparen?')">
        ⚖️ Case 3 (Regulatorik RAG): § 37 LBO BW Stellplatzreduktion Karlsruhe
      </button>
      <button class="preset-btn" onclick="setPreset('Gewerbemakler', 'Vergleiche Ulm und Neu-Ulm anhand der daten.bw-Daten für einen neuen Bürostandort.')">
        🛑 Case 4 (Harter Grenzfall): Ulm (BW) vs. Neu-Ulm (Bayern!)
      </button>
      <button class="preset-btn" onclick="setPreset('Privatanleger', 'Lohnt sich ein Hauskauf in Todtmoos im Schwarzwald, wenn meine Mieter täglich mit dem Zug pendeln wollen?')">
        ⚠️ Case 5 (Red-Flag Mobilität): Todtmoos ohne Bahnanschluss
      </button>
    </section>

    <section class="panel">
      <div class="meta-bar" id="meta-bar" style="display:none;"></div>
      <div id="report-output">
        <p style="color: var(--muted);">Wähle links einen Demo-Fall oder gib eine beliebige Stadt/Adresse in Baden-Württemberg ein, um ein quellenbasiertes Standort-Exposé mit <code>daten.bw</code>-, <code>MobiData BW</code>- und <code>RAG</code>-Belegen zu generieren.</p>
      </div>
    </section>
  </main>

  <script>
    function setPreset(persona, query) {
      document.getElementById('persona').value = persona;
      document.getElementById('query').value = query;
    }

    async function runBriefing() {
      const btn = document.getElementById('run-btn');
      const out = document.getElementById('report-output');
      const meta = document.getElementById('meta-bar');
      const persona = document.getElementById('persona').value;
      const query = document.getElementById('query').value;
      const mode = document.getElementById('mode').value;

      btn.disabled = true;
      btn.textContent = '⏳ Analysiere daten.bw, MobiData BW & RAG...';
      meta.style.display = 'none';
      out.innerHTML = '<p style="color: var(--muted);">MCP-Tools (SQL + Geo-Radius + pgvector RAG + Skills) werden ausgeführt...</p>';

      try {
        const res = await fetch('/api/briefing', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query, persona, via_n8n: mode === 'auto' })
        });
        const data = await res.json();
        meta.style.display = 'flex';
        meta.innerHTML = `
          <span class="pill score">Score: ${data.overall_score}/100</span>
          <span class="pill">Engine: ${data.engine_used}</span>
          <span class="pill">Skills: ${(data.skills_applied || []).length} aktiv</span>
          <span class="pill">Quellen: ${(data.citations || []).length}</span>
          <span class="pill">Write-Ops: ${(data.write_actions || []).length}</span>
          <span class="pill">Latenz: ${data.latency_ms} ms</span>
        `;
        out.innerHTML = marked.parse(data.report_markdown || 'Keine Ausgabe.');
      } catch (err) {
        out.innerHTML = '<p style="color:#f87171;">Fehler beim Abruf: ' + err + '</p>';
      } finally {
        btn.disabled = false;
        btn.textContent = '🚀 Quellenbasiertes Briefing erstellen';
      }
    }
  </script>
</body>
</html>
"""
