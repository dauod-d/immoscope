---
name: portfolio-comparison
description: Vergleicht 2 oder mehr Städte/Regionen in Baden-Württemberg systematisch für Portfolio-Entscheidungen und speichert Watchlists.
---

# Skill: Systematischer Multi-Standort- & Portfolio-Vergleich

Aktiviere diesen Skill, sobald eine Anfrage zwei oder mehr Städte/Gemeinden vergleicht (z. B. *"Pforzheim vs. Karlsruhe vs. Heilbronn"* oder *"Tübingen oder Reutlingen"*).

## Vorgehensweise in 4 Schritten

1. **Paralleler Datenabruf:** Rufe für **jeden** angefragten Ort `resolve_bw_location`, `get_demographics_and_housing` und `get_mobility_and_rail_score` auf. Falls einer der Orte außerhalb von Baden-Württemberg liegt (z. B. *Neu-Ulm* in Bayern oder *Ludwigshafen* in RLP), kennzeichne diesen sofort als außerhalb des `daten.bw`-Geltungsbereichs!
2. **Strukturierte Vergleichstabelle:** Erstelle eine Markdown-Tabelle mit folgenden Spalten:
   - Standort & `AGS`
   - Einwohner & 5J-Wachstum (%)
   - Altersfokus (`<25 J.` / `65+ J.`)
   - Ø Wohnungsgröße (m²)
   - Richtmiete / Bodenrichtwert
   - Bahn-Abfahrten/Tag & ÖPNV-Klasse
   - Mietpreisbremse BW
   - Zielgruppen-Score (0–100)
3. **Differenzierte Kapitalallokations-Empfehlung:**
   - Benenne klar den **Core-/Stabilitäts-Sieger** (z. B. stärkstes Wachstum & ICE-Knoten) vs. den **Value-Add-/Rendite-Sieger** (z. B. günstigerer Einstieg & keine Mietpreisbremse).
4. **Persistenz (Write-Tool):** Wenn der Nutzer eine Watchlist wünscht oder für einen Immobilienfonds/Makler mehrere Orte prüft, speichere das Ranking über das MCP-Write-Tool `update_investor_watchlist` in der Datenbank.
