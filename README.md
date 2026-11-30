# ImmoScope BW – KI-Standort- & Exposé-Planer auf Basis von `daten.bw`

> **BIS5151: Generative Artificial Intelligence (WS 2026/27)** – Hochschule Pforzheim (Prof. Dr. Manuel Fritz, MBA)  
> **Starting Point:** `daten.bw` & `MobiData BW` (Offene Verwaltungs- und Mobilitätsdaten Baden-Württemberg)

**ImmoScope BW** erstellt für **Immobilienfonds**, **Gewerbemakler** und **private Kapitalanleger** in Sekunden quellenbasierte Standort-Briefings, Portfolio-Rankings und Kunden-Exposés für Städte und Adressen in Baden-Württemberg – kombiniert aus exakten amtlichen Strukturdaten (`SQL`), Geokoordinaten-Umkreissuche (`Bahn/ÖPNV/Verkehr`), regulatorischem `pgvector`-RAG (`LBO BW`, `Mietpreisbremse BW`, `Grundsteuer BW`) und 5 modularen Agent-Skills (`SKILL.md`).

---

## 🚀 Schnellstart in 1 Befehl (100 % Reproduzierbar)

Voraussetzung: **Docker Desktop** ist gestartet.

```bash
docker compose up -d --build
```

Nach ca. 20–30 Sekunden sind alle Container, Datenbank-Tabellen, `daten.bw`-Datensätze, RAG-Chunks und n8n-Workflows automatisch einsatzbereit:

| Dienst | URL | Beschreibung |
| :--- | :--- | :--- |
| **Investor Demo-Cockpit (UI)** | `http://localhost:8000` | Interaktives Web-Frontend für Einzel-Exposés, Portfolio-Vergleiche & Hard-Cases |
| **n8n Workflow Automation** | `http://localhost:5678` | 4 vorimportierte Workflows (Webhook-Intake, Nightly CKAN Sync, 30-Case Evaluator, MCP-SSE Agent) |
| **Official MCP SSE Endpoint** | `http://localhost:8000/mcp/sse` | Model Context Protocol Server (6 Read/Write-Tools + Skills-Loader) |
| **Health & DB Check** | `http://localhost:8000/api/health` | Status aller Tabellen, geladenen Skills und LLM-Konfiguration |

---

## 🧠 LLM-Konfiguration (Ollama lokal / HS-Pforzheim-Server / Gemini API)

Das System läuft **sofort nach `docker compose up`** auch ohne API-Key im deterministischen, tool-gestützten Synthese-Modus und nutzt automatisch ein Sprachmodell, sobald eines erreichbar ist (konfigurierbar in `.env`, Vorlage in `.env.example`):

1. **Lokales Ollama oder HS-Pforzheim Uni-Server (Empfohlen, 0 € Token-Kosten):**
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://host.docker.internal:11434   # oder URL des HS-Pforzheim Ollama-Servers
   OLLAMA_MODEL=llama3.2
   OLLAMA_EMBED_MODEL=nomic-embed-text
   ```
2. **Optional Google Gemini API (zum schnellen Cloud-Testen):**
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=dein_api_key_hier
   GEMINI_MODEL=gemini-2.5-flash
   ```
   Danach einfach `docker compose up -d` ausführen, um die geänderte `.env` zu übernehmen.

---

## 🏗️ Überblick der 4 Pflicht-Bausteine ("Very Good"-Umfang)

1. **n8n (`n8n/workflows/` – 4 Workflows):**
   - `WF1`: Aktiver Webhook-Workflow (`/webhook/immoscope-briefing`) für Standort-Exposés
   - `WF2`: 24h-Schedule-Workflow zur Live-Synchronisation mit den CKAN-APIs von `daten.bw` und `MobiData BW`
   - `WF3`: Automatisierter Benchmark-Runner für alle **30 vorab fixierten Testfälle**
   - `WF4`: Interaktiver Chat-Agent mit offiziellem `MCP Client (SSE)` Node (`http://mcp-server:8000/mcp/sse`)
2. **MCP Server (`mcp_server/` – 6 Domänen-Tools + Skills-Tool):**
   - *Read:* `mcp_resolve_bw_location`, `mcp_get_demographics_and_housing`, `mcp_get_mobility_and_rail_score`, `mcp_retrieve_rag_sources`, `mcp_get_agent_skill`
   - *Write:* `mcp_save_expose_report` (speichert Exposés in PostgreSQL), `mcp_update_investor_watchlist` (pflegt Portfolio-Watchlists)
3. **Skills (`skills/*/SKILL.md` – 5 Prozeduren):**
   - `investor-scoring`, `expose-template`, `source-citation`, `portfolio-comparison`, `risk-and-limitations-check`
4. **RAG (`data/rag_corpus/` – 3+ Wissensdatensätze in PostgreSQL `pgvector` + German FTS):**
   - Datensatz 1: Methodik, Indikatoren & Lizenzrecht (`daten.bw` / StatLA BW / `dl-de/by-2-0`)
   - Datensatz 2: Immobilien-Regulatorik BW (`§ 37 LBO BW`, Mietpreisbremse BW, PV-Pflicht `KlimaG BW`, Grundsteuer B `LGrStG BW`)
   - Datensatz 3: Regionale Wohnungs- und Gewerbeimmobilien-Strukturprofile BW

---

## 🧪 Reproduzierbare Evaluation ausführen (30 Testfälle)

Alle 30 Testfälle wurden **vor dem Bau** in `evaluation/test_cases.json` fixiert (siehe Git-Root-Commit). Testlauf per CLI oder n8n Workflow 3 starten:

```bash
curl -X POST http://localhost:8000/api/evaluate -H "Content-Type: application/json" -d "{\"only_core_10\": false, \"run_label\": \"readme-repro-check\"}"
```

Details zu Architektur, Business-Implikationen, Kosten, Limitationen und GenAI-Stumbling-Blocks stehen in **[PROJECT_DESCRIPTION.md](PROJECT_DESCRIPTION.md)**.
