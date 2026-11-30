---
name: expose-template
description: Standardisiertes Berichtsformat für quellenbasierte Standort-Briefings und Immobilien-Exposés in Baden-Württemberg.
---

# Skill: Exposé- & Standort-Briefing-Struktur

Jedes vollständige Standort-Exposé für einen einzelnen Standort MUSS exakt die folgenden 7 Abschnitte in sauberem Markdown enthalten. Speichere fertige Einzel-Exposés abschließend über das MCP-Write-Tool `save_expose_report` in der Datenbank.

## Verbindliches Berichts-Template

```markdown
# Standort-Briefing: <Stadt / Adresse> (AGS: <8-stelliger AGS>)
**Zielgruppe:** <Privatanleger | Gewerbemakler | Immobilienfonds> | **Gesamt-Score:** <XX>/100 (<Ampel-Urteil>)

## 1. Management Summary
Kurze Kernaussage (3–4 Sätze), ob und für welches Immobilienprodukt (z. B. 2-Zimmer-Bestand, Neubau-Geschosswohnung, Büro/Handel, Seniorenwohnen) sich der Standort eignet.

## 2. Demografie & Einwohnergruppen
- Einwohnerzahl & 5-Jahres-Trend (`pop_growth_5y_pct`)
- Altersgruppen (`< 25 J.`, `25–64 J.`, `65+ J.`) und Ableitung der passenden Mieterzielgruppe

## 3. Wohnungsmarkt & Grundriss-Fit
- Durchschnittliche Wohnungsgröße (`avg_apartment_sqm` in m²) & Wohnfläche pro Kopf
- Einordnung des Richtmietniveaus (`rent_index_eur_sqm`) und Bodenrichtwerts (`bodenrichtwert_eur_sqm`)
- Konkrete Empfehlung zur optimalen Wohnungs-/Flächengröße (inkl. Hinweis auf Stadt-/Land-Effekt bei EFH-Bestand)

## 4. Mobilität, Schiene & Verkehrsinfrastruktur
- Nächster Bahnhof / Knotenpunkt, Distanz, Linienangebot & tägliche Abfahrten (`daily_rail_departures`)
- ÖPNV-Güteklasse (`A–E`), E-Ladesäulen im 1-km-Radius & tägliche Straßenverkehrsstärke (`avg_daily_traffic_kfz`)

## 5. Regulatorik-Check Baden-Württemberg (RAG)
- Status **Mietpreisbremse / Kappungsgrenze BW** am Standort
- Relevante Hinweise zu **§ 37 LBO BW** (Stellplatzreduktion durch ÖPNV), **PV-Pflicht (KlimaG BW)** und **Grundsteuer B (Bodenwertmodell BW)**

## 6. Chancen, Risiken & Methoden-Limitationen
- Top-2 Chancen & Top-2 Standortrisiken (inkl. Makro- vs. Mikrolagen-Hinweis)

## 7. Verifiziertes Quellenverzeichnis (dl-de/by-2-0)
Aufzählung aller verwendeten `daten.bw`-, `MobiData BW`- und `RAG`-Quellen mit Stichtag/Kapitel.
```
