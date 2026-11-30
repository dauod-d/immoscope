# Projektbeschreibung: ImmoScope BW

## 1. Unternehmen & Problemstellung ("Company & Problem")
- **Das Unternehmen:** **ImmoScope BW** ist ein B2B-/Prosumer-PropTech-Startup, das eine quellenbasierte Standort- und Exposé-Plattform für den baden-württembergischen Immobilienmarkt anbietet.
- **Kunden & Nutzer:**
  1. **Gewerbe- und Wohnimmobilienmakler:** Erstellen fundierte, lizenzkonforme Lage-Exposés für Kaufinteressenten.
  2. **Immobilienfonds & Projektentwickler:** Prüfen Kommunen und Mikrolagen systematisch auf Bevölkerungswachstum, ÖPNV-Stellplatzhebel (§ 37 LBO BW) und Wohnungsgrößen-Bedarf.
  3. **Private Kapitalanleger:** Validieren vor dem Wohnungskauf objektiv, ob Demografie, Bahnanschluss und Mietrecht zum Investment passen.
- **Was heute schmerzt ("What hurts today"):** Relevante Daten in Baden-Württemberg liegen verstreut in CSV-Tabellen des Statistischen Landesamts (`daten.bw`), Geo-Feeds der NVBW (`MobiData BW`), Gesetzestexten (`LBO BW`, Mietpreisbegrenzungsverordnung, Grundsteuergesetz BW) und regionalen Strukturberichten. Manuelle Recherche kostet **3 bis 5 Stunden pro Objekt** (ca. 250–400 EUR Analystenkosten). Freie Standard-Chatbots (ChatGPT) halluzinieren dagegen regelmäßig Einwohnerzahlen, Bahn-Abfahrten oder veraltete Mietpreisbremsen-Gebiete.

## 2. Systemarchitektur & Begründung jedes Bausteins

| Baustein | Wo sitzt er? | Warum genau dort? (Echter Mehrwert statt Selbstzweck) |
| :--- | :--- | :--- |
| **n8n** | Orchestrierungs-, Trigger- & Automationsschicht (`:5678`) | Steuert Eingangs-Webhooks (WF1), zeitgesteuerte 24h-CKAN-Synchronisation mit `daten.bw` (WF2), automatisierte 30-Case-Evaluationsläufe (WF3) und den MCP-Chat-Agenten (WF4). |
| **MCP Server** | Python `FastMCP` + `PostgreSQL` (`:8000/mcp/sse`) | Kapselt exakte SQL-Abfragen per `AGS`, Haversine-Umkreissuche für Bahnhöfe/Ladesäulen und DB-Schreibzugriffe (`save_expose_report`, `update_investor_watchlist`). Verhindert Rechenfehler und Zahlen-Halluzinationen des LLMs. |
| **Skills** | 5 modulare `SKILL.md`-Dateien (`skills/`) | Trennt fachliche Geschäftslogik (Zielgruppen-Scoring, 7-teiliges Exposé-Template, Zitierpflicht `dl-de/by-2-0`, Landesgrenzen-Prüfung) sauber vom Programmcode. Makler oder Fonds können Gewichtungen anpassen, ohne Python-Code zu ändern. |
| **RAG** | `PostgreSQL` + `pgvector` + German FTS (`rag_chunks`) | Beantwortet unstrukturierte Rechts-, Methodik- und Marktfragen (z. B. Stellplatzreduktion nach § 37 LBO BW, Bodenwertmodell Grundsteuer BW, Zensus-Verzerrung bei EFH-Quoten) mit exakten Kapitel-Zitaten. |

## 3. Daten-Merging-Konzept (`daten.bw` + `MobiData BW`)
1. **Gemeindeebene (Tabellarisch):** Verknüpfung über den **8-stelligen Amtlichen Gemeindeschlüssel (`AGS`, Präfix `08` für BW)**.
2. **Mikrolage / Verkehr (Punkt-Geodaten):** Koordinatenbasierte Umkreisberechnung (`Haversine` über `lat`/`lon`) zu SPNV-/Fernbahnhöfen, E-Ladepunkten und Straßenverkehrszählstellen.

## 4. Kosten, Betrieb & Risiken ("Costs and Risks")
- **Infrastrukturkosten:**
  - *Lokal / On-Premise (Docker + Ollama / HS-Pforzheim-Server):* **0,00 EUR variable API-Kosten pro Exposé**, volle Datenhoheit über Suchprofile und Kunden-Watchlists.
  - *Cloud-Produktivbetrieb (optional für SaaS-Kunden):* Kleiner Hetzner/EU-VPS (ca. 25–45 EUR/Monat) + optionales EU-gehostetes LLM/Gemini Flash (< 0,01 EUR pro Exposé).
- **Zentrale Risiken & Gegenmaßnahmen:**
  1. *Zahlen-Halluzination:* Gelöst durch strikte Trennung (Zahlen nur aus SQL-MCP-Tools + automatischer Numeric-Grounding-Check).
  2. *Grenzstädte außerhalb BW (z. B. Neu-Ulm in Bayern vs. Ulm in BW):* Gelöst durch `AGS`-Präfix-Wächter (`08xxxxxx`) im Tool `resolve_bw_location`.
  3. *Fehlinterpretation von Gemeinde-Durchschnitten:* Gelöst durch Pflicht-Hinweis auf den Stadt-/Land-Effekt bei Einfamilienhäusern (`risk-and-limitations-check`).

## 5. Business-Implikationen (Prozesse, Rollen & Einsatzgrenzen)
- **Veränderte Rollen & Prozesse:**
  - *Junior-Analysten / Makler-Assistenz:* Statt 4 Stunden Copy-Paste aus Ämterportalen erfolgt in 2 Minuten die Erstellung des Roh-Exposés; die gewonnene Zeit fließt in die **Vor-Ort-Prüfung der Mikrolage** (Bauzustand, Hausgemeinschaft, Lärm, Energieausweis).
  - *Investment-Komitee (Fonds):* Erhält standardisierte, vergleichbare 0–100-Scorecards mit einheitlicher Quellenbasis über alle geprüften BW-Städte hinweg.
- **Wo wir das System bewusst NICHT einsetzen ("Where NOT to deploy"):**
  - **Keine automatisierte Kaufentscheidung ohne Objektbesichtigung:** `daten.bw` kennt weder feuchte Keller noch Sanierungsstau im Gemeinschaftseigentum.
  - **Keine Beleihungswert- oder Verkehrswertgutachten nach ImmoWertV (§ 194 BauGB):** Dafür sind zertifizierte Sachverständige und Kaufpreissammlungen der Gutachterausschüsse gesetzlich vorgeschrieben.
  - **Keine Standorte außerhalb Baden-Württembergs** ohne vorherige Anbindung des jeweiligen Landesportals (z. B. `open.bydata.de` für Bayern).

## 6. Dokumentierte GenAI-Erfahrungen & Stumbling Blocks
1. **Stumbling Block 1 – Substring-Falle bei Doppelstädten (`Ulm` vs. `Neu-Ulm`):**
   - *Problem:* Ein naiver Ortsabgleich erkannte im String `"Neu-Ulm"` das Wort `"Ulm"` und ordnete die bayerische Stadt fälschlich dem baden-württembergischen Stadtkreis Ulm (`AGS 08421000`) inkl. LBO BW zu.
   - *Lösung:* Negativer Wortgrenzen-Regex (`(?<![a-zäöüß-])`) und vorrangige Prüfung bekannter Nachbarbundesland-Städte (`Neu-Ulm` → Bayern `09775135`, `Ludwigshafen` → RLP `07314000`) in `core_tools.py`.
2. **Stumbling Block 2 – CKAN-Domain-Varianten & Netzwerkabhängigkeit:**
   - *Problem:* KI-generierte Beispielskripte verweisen oft auf veraltete Unterpfade von `daten-bw.de` oder scheitern, wenn im Vorlesungsnetz/Docker-Container eine API drosselt.
   - *Lösung:* Zweistufige Architektur aus versionierten `AGS`-Kerndatensätzen für garantierten Offline-Start (`docker compose up`) plus entkoppeltem CKAN-Sync-Workflow (`WF2`) gegen `daten-bw.de` und `mobidata-bw.de`.
3. **Stumbling Block 3 – Windows CRLF vs. Linux Container Entrypoints:**
   - *Problem:* Unter Windows ausgecheckte `.sh`-Startskripte führen in `n8nio/n8n`-Containern wegen `\r\n`-Zeilenumbrüchen häufig zu Startfehlern beim Reproduzieren durch Dritte.
   - *Lösung:* `.gitattributes` auf `eol=lf` fixiert und den automatischen n8n-Workflow-Import direkt als Inline-Shell-Kommando in `docker-compose.yml` eingebettet.
