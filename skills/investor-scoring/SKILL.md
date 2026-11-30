---
name: investor-scoring
description: Berechnet einen transparenten Standort-Score (0-100 Punkte) gewichtet nach Zielgruppe (Privatanleger, Gewerbemakler, Immobilienfonds).
---

# Skill: Zielgruppenspezifisches Standort-Scoring (0–100 Punkte)

Wende dieses Scoring-Modell immer dann an, wenn ein Standort oder mehrere Standorte in Baden-Württemberg für eine Investitionsentscheidung bewertet werden.

## 1. Teilscores (jeweils 0–100 Punkte) aus den MCP-Daten ableiten

1. **Demografie-Score (`S_demo`):**
   - `pop_growth_5y_pct >= 3.0%` → 90–100 Pkt.
   - `1.5% <= pop_growth_5y_pct < 3.0%` → 75–89 Pkt.
   - `0.0% <= pop_growth_5y_pct < 1.5%` → 55–74 Pkt.
   - `pop_growth_5y_pct < 0.0%` → 25–50 Pkt. (Demografisches Schrumpfungsrisiko!)
2. **Mobilitäts- & Schienen-Score (`S_mob`):**
   - ÖPNV-Güteklasse `A` und `daily_rail_departures >= 300` → 88–100 Pkt.
   - ÖPNV-Güteklasse `A` oder `B` mit `100–299` Abfahrten → 70–87 Pkt.
   - ÖPNV-Güteklasse `C` (`< 100` Abfahrten) → 45–65 Pkt.
   - Kein SPNV-Anschluss (`daily_rail_departures == 0`, Klasse `E`) → 10–25 Pkt.
3. **Rendite- & Einstiegs-Score (`S_yield`):**
   - Verhältnis `rent_index_eur_sqm * 12 / bodenrichtwert_eur_sqm` hoch + `mietpreisbremse_active == false` → 80–95 Pkt. (z. B. Aufholstandorte wie Pforzheim, Mühlacker, Aalen).
   - Hoher Bodenrichtwert (`> 1.300 EUR/m²`) + `mietpreisbremse_active == true` → 50–68 Pkt. (Core-Sicherheit, aber niedrige Anfangsrendite).
4. **Wirtschafts- & Frequenz-Score (`S_econ`):**
   - Kombination aus Anteil Erwerbsfähiger (`share_25_64_pct`), KFZ-Tagesfrequenz (`avg_daily_traffic_kfz`) und E-Ladeinfrastruktur (`ev_charging_points_1km`).

## 2. Zielgruppen-Gewichtung

- **Privatanleger:** `0.30 * S_mob + 0.30 * S_yield + 0.25 * S_demo + 0.15 * S_econ`
  - *Fokus:* Bezahlbarer Einstieg, sichere Vermietbarkeit an Pendler/Studierende, Mietanpassungsspielraum.
- **Immobilienfonds:** `0.35 * S_demo + 0.30 * S_mob + 0.20 * S_econ + 0.15 * S_yield`
  - *Fokus:* Langfristiges Wachstum, Drittverwendungsfähigkeit, Stellplatzreduktion nach § 37 LBO BW durch ÖPNV-Güteklasse A.
- **Gewerbemakler:** `0.35 * S_econ + 0.35 * S_mob + 0.20 * S_demo + 0.10 * S_yield`
  - *Fokus:* Kunden-/Pendlerfrequenz (Schiene + Straße DTV), Einzugsgebiet, Sichtbarkeit und E-Ladepunkte.

## 3. Ampel-Urteil
- **80–100 Punkte:** Starke Standortempfehlung (*Go / Core-Target*)
- **65–79 Punkte:** Selektive Empfehlung (*Prüfung der Mikrolage & Objektkonditionen*)
- **Unter 65 Punkte:** Zurückhaltung / Spezial-Nische (*Watch / Red-Flag beachten*)
