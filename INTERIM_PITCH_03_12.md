# Leitfaden für eure Interim Presentation am Donnerstag, 03.12.2026 (10 Minuten)

Laut Vorlesungsfolien (Folie 11 & 13) ist die Interim Presentation **Pflicht, aber unbenotet** (10 Min.) und soll genau diese 5 Punkte zeigen:
1. **Company & Scenario** (Wer seid ihr, wer ist der Kunde?)
2. **Problem & Business Benefits** (Was schmerzt heute, was spart euer Produkt?)
3. **Architecture** (Wo sitzen n8n, MCP, Skills und RAG – und warum genau dort?)
4. **First Case End-to-End (Live-Demo)**
5. **Next Steps bis zum 20.01.2027**

---

## Empfohlene Folien- & Zeitstruktur (10 Minuten für 3–4 Teammitglieder)

### Folie 1–2: Startup & Kundenproblem (2 Min.)
- **Startup:** *ImmoScope BW* – KI-Plattform für quellenbasierte Standort- & Portfolio-Exposés in Baden-Württemberg.
- **Zielkunden:** Immobilienfonds, Gewerbemakler und private Kapitalanleger.
- **Schmerzpunkt heute:** Wer prüft, ob sich z. B. Pforzheim vs. Karlsruhe lohnt, sucht 3–5 Stunden manuell in StatLA-Tabellen, NVBW-Fahrplänen, Mietpreisbremsen-Listen und Landesbauordnung – oder nutzt Standard-ChatGPT und riskiert erfundene Zahlen & falsche Rechtsangaben.
- **Business Benefit:** Reduktion der Recherchezeit von **4 Stunden auf < 60 Sekunden**, 100 % verifizierte `daten.bw`-Zahlen + Gesetzeszitate (`dl-de/by-2-0` lizenzkonform für Kunden-Exposés).

### Folie 3: Daten-Merging & Systemarchitektur (2,5 Min.)
- Zeigt das Mermaid-Diagramm aus dem Plan:
  - **Daten-Merging gelöst:** Gemeindestatistiken (Einwohner, Altersgruppen, Ø Wohnungsgröße) über den **8-stelligen `AGS`** + Verkehrs-/Bahndaten über **Geokoordinaten-Radius**.
  - **Klare Rollentrennung der 4 Bausteine:**
    - **MCP + SQL:** Exakte Zahlen & Geo-Distanzen + Speichern von Exposés/Watchlists (kein Halluzinieren bei Zahlen!).
    - **RAG (`pgvector`):** Unstrukturierte Rechts- & Methodiktexte (§ 37 LBO BW Stellplatzreduktion, Mietpreisbremse BW, Grundsteuer BW) mit Zitaten.
    - **Skills (`SKILL.md`):** 5 austauschbare Fachprozeduren (Scoring je Investor-Typ, Exposé-Template, Zitierregeln, Landesgrenzen-Check).
    - **n8n:** Webhook-Orchestrierung, Nightly CKAN-Sync und automatisierter Test-Runner.

### Folie 4: Live-Demo – 1. End-to-End-Case (3,5 Min.)
1. Öffnet `http://localhost:8000` (und im zweiten Tab `http://localhost:5678` mit dem aktiven n8n-Workflow `WF1`).
2. **Demo-Klick 1 (Standard-Case):** *„Bahnhofstraße 10, 75172 Pforzheim“* für Privatanleger → zeigt live Score, exakte Einwohner-/Wohnflächenzahlen (`daten.bw`), Pforzheim Hbf Abfahrten (`MobiData BW`), Mietpreisbremsen-Status und Quellenverzeichnis.
3. **Kurzer Bonus-Klick (30 Sek., beeindruckt den Investor sofort):** *„Vergleiche Ulm und Neu-Ulm“* → zeigt, dass das System Ulm (`AGS 08421000`) voll analysiert, aber **Neu-Ulm sofort als Bayern erkennt** statt falsche BW-Daten zu erfinden!

### Folie 5: Vorab-Evaluation & Nächste Schritte bis Januar (2 Min.)
- **Bereits erledigt:** 30 systematische Testfälle **vor dem Bau** in Git fixiert (`TC-01` bis `TC-30`), Docker-Stack läuft lokal mit einem Befehl (`docker compose up`).
- **Nächste Schritte bis zum 20.01.2027:**
  1. Anbindung an den **HS-Pforzheim Ollama-Server** (URL heute bei Prof. Fritz erfragen!) für große lokale Sprachmodelle & `pgvector`-Embeddings ohne Cloud-Kosten.
  2. Erweiterung des Gemeindedatensatzes über den automatisierten CKAN-Sync (`WF2`) auf weitere BW-Kreise.
  3. Durchführung und Auswertung der 30er-Testreihe über `WF3` inkl. Fehleranalyse nach Ursachen für den finalen Investor-Pitch.
