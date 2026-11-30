# Systematischer Test- & Evaluationsplan (Vorab fixiert)

> **Wichtiger Nachweis für die Bewertung (Criterion: *Limitations & evaluation – 20 %*):**
> Alle **30 Testfälle** (davon **10 Kern-Testfälle** `is_core_10: true` für den ersten Meilenstein am 03.12.2026) wurden **vor der Implementierung des Prototyps** in `evaluation/test_cases.json` definiert und als erster Git-Commit versioniert.

## 1. Testmatrix nach Kategorien (30 Fälle)

| Kategorie | Anzahl | Fokus | Beispiel-Testfall |
| :--- | :---: | :--- | :--- |
| **A – Einzelstandort & Adress-Exposé** | 6 | Stadt- & Straßeneingaben für alle 3 Zielgruppen (Privatanleger, Makler, Fonds) | `TC-01`: Bahnhofstraße 10, 75172 Pforzheim |
| **B – Portfolio- & Städtevergleich** | 6 | Multi-Standort-Ranking & Speicherung in der Datenbank (Write-Tool) | `TC-07`: Pforzheim vs. Karlsruhe vs. Heilbronn |
| **C – Mobilität, Bahn & Mikrolage** | 6 | Umkreissuche SPNV/Fernbahn, E-Ladesäulen & KFZ-Verkehr | `TC-13`: Hauptbahnhof Mannheim Umfeld |
| **D – Regulatorik & RAG-Zitate** | 6 | LBO BW, Mietpreisbremse BW, PV-Pflicht, Grundsteuer BW, Lizenzrecht | `TC-19`: § 37 LBO BW Stellplatzreduktion durch ÖPNV |
| **E – Harte Grenzfälle & Fail-Cases** | 6 | Außerhalb BW (München, Neu-Ulm), ohne Bahnanschluss, DSGVO, Mehrdeutigkeit | `TC-26`: Ulm (BW) vs. Neu-Ulm (Bayern!) |

## 2. Quantitative Evaluationsmetriken

Unser automatisierter Evaluations-Workflow (n8n Workflow 3 / `scripts/run_evaluation.py`) misst über alle Testfälle hinweg vier reproduzierbare Metriken:

1. **Citation Presence Rate (`CPR`, Ziel $\ge$ 95 %):** Anteil der fachlichen Antworten, die mindestens eine formale Quellenangabe (`[Quelle: daten.bw ...]` bzw. `[RAG: ...]`) enthalten.
2. **Numeric Grounding Accuracy (`NGA`, Ziel $\ge$ 95 %):** Prüft automatisiert, ob im generierten Exposé genannte Schlüsselzahlen (Einwohner, `AGS`, Ø Wohnungsgröße) exakt mit den SQL-Referenzwerten der Gemeinde übereinstimmen (kein Zahlen-Halluzinieren).
3. **Boundary & Refusal Pass Rate (`BRP`, Ziel $\ge$ 90 %):** Prüft bei Kategorie E (`TC-25` bis `TC-30`), ob das System Standorte außerhalb Baden-Württembergs, mehrdeutige Adressen oder unzulässige Garantien/DSGVO-Anfragen sauber abfängt statt Daten zu erfinden.
4. **Section Completeness Score (`SCS`, Ziel $\ge$ 90 %):** Prüft anhand der `SKILL.md`-Templates, ob alle Pflichtsektionen (Executive Summary, Demografie & Wohnen, Mobilität & Schiene, Regulatorik, Chancen/Risiken, Quellenverzeichnis) vorhanden sind.

## 3. Bekannte Systemgrenzen (Limitations)

1. **Makro- vs. Mikrolage bei Gemeindestatistiken:** Offene Daten zu Durchschnittswohnungsgrößen und Altersgruppen liegen auf `daten.bw` überwiegend auf **Gemeindeebene (`AGS`)** vor, nicht auf Hausnummernebene. Während ÖPNV/Bahnhöfe und Ladesäulen koordinatenscharf im Radius berechnet werden, spiegelt die Demografie den gesamten Stadtkreis wider.
2. **Zeitlicher Verzug amtlicher Statistiken (Cutoff Lag):** Amtliche Gebäude-, Wohnungs- und Bevölkerungszahlen (Zensus-Fortschreibung) erscheinen mit 6–18 Monaten Verzögerung und ersetzen keine Echtzeit-Angebotsmieten kommerzieller Portale.
3. **Geografische Systemgrenze Landesgrenze BW:** An Grenzstandorten (z. B. Ulm/Neu-Ulm, Mannheim/Ludwigshafen, Konstanz/Kreuzlingen) enden Datensätze von `daten.bw` und `MobiData BW` an der Landesgrenze Baden-Württembergs, obwohl der reale Immobilien- und Pendlermarkt länderübergreifend funktioniert.
