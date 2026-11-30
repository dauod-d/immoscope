---
name: source-citation
description: Erzwingt überprüfbare Quellenangaben für alle Zahlen und Rechtshinweise und verhindert Halluzinationen.
---

# Skill: Strikte Quellenangabe & Anti-Halluzinations-Regeln

Vertrauenswürdigkeit gegenüber Investoren hat oberste Priorität. Jede Zahl und jede regulatorische Aussage muss auf ein konkretes Tool-Ergebnis zurückführbar sein.

## 1. Goldene Regeln für Zahlen (Zero-Hallucination Policy)
1. **Niemals Zahlen schätzen oder aus dem Sprachmodell-Gedächtnis ergänzen:** Verwende für Einwohner, Altersanteile, Wohnungsgrößen, Abfahrtszahlen, Bodenrichtwerte und Entfernungen **ausschließlich** die Rückgabewerte der MCP-Tools `get_demographics_and_housing` und `get_mobility_and_rail_score`.
2. **Fehlende Daten offen benennen:** Wenn ein Wert nicht in den offenen Daten von `daten.bw` enthalten ist (z. B. exakte Ist-Miete einer Einzelwohnung, Leerstandsquote einzelner Straßenzüge), schreibe explizit: *"Nicht in offenen Verwaltungsdaten (`daten.bw`) enthalten – Objektprüfung vor Ort erforderlich."*

## 2. Verbindliches Zitierformat im Fließtext
- **Für Gemeindestatistiken (`daten.bw` / StatLA BW):**
  `[Quelle: daten.bw | <source_dataset_id>, Stand <data_year>]`
- **Für Bahn-, ÖPNV-, Lade- und Verkehrsdaten (`MobiData BW` / NVBW):**
  `[Quelle: MobiData BW | <source_dataset_id>]`
- **Für Gesetzestexte, Methodik & Marktberichte aus der Vektordatenbank (`RAG`):**
  `[RAG: <doc_title> | <section>]`

## 3. Pflicht-Lizenzvermerk am Ende jedes Briefings
Füge unter dem Quellenverzeichnis stets den Lizenzhinweis gemäß Datenlizenz Deutschland hinzu:
> *Datenlizenz-Hinweis: Offene Verwaltungs- und Mobilitätsdaten bereitgestellt über daten.bw (Statistisches Landesamt BW) und MobiData BW (NVBW) unter der Lizenz „Datenlizenz Deutschland – Namensnennung – Version 2.0“ (`dl-de/by-2-0`). Eigene Aufbereitung und Aggregation durch ImmoScope BW.*
