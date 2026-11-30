# Datensatz 1: Methodik, Indikatoren & Lizenzrecht offener Verwaltungsdaten (daten.bw / StatLA BW / MobiData BW)

## Kapitel 1.1: Datenherkunft und CKAN-Architektur von daten.bw
Das Open-Data-Portal des Landes Baden-Württemberg (`daten.bw` unter `https://www.daten-bw.de`) bündelt offene Verwaltungsdaten von Ministerien, dem Statistischen Landesamt Baden-Württemberg (StatLA BW), dem Landesamt für Geoinformation und Landentwicklung (LGL) sowie den Kommunen. Ergänzt wird es im Mobilitätssektor durch die Landesplattform **MobiData BW** (`https://www.mobidata-bw.de`), betrieben durch die Nahverkehrsgesellschaft Baden-Württemberg (NVBW). Beide Plattformen stellen Metadaten und Ressourcen über standardisierte **CKAN Action APIs** (`/api/3/action/package_search`) bereit.

## Kapitel 1.2: Amtlicher Gemeindeschlüssel (AGS) als Primärschlüssel
Um Datensätze unterschiedlicher Behörden fehlerfrei zusammenzuführen (Data Merging), dient in Baden-Württemberg der **8-stellige Amtliche Gemeindeschlüssel (AGS)** als eindeutiger Identifikator jeder der 1.101 Gemeinden:
- Stellen 1–2: `08` steht bundesweit für das Bundesland Baden-Württemberg (z. B. `09` = Bayern, `07` = Rheinland-Pfalz, `06` = Hessen). Liegt eine Gemeinde nicht im Schlüsselbereich `08xxxxxx` (z. B. Neu-Ulm mit `09775135` in Bayern oder Ludwigshafen mit `07314000` in Rheinland-Pfalz), ist sie **nicht Bestandteil der Landesdatenbank `daten.bw`**.
- Stelle 3: Regierungsbezirk (`1` = Stuttgart, `2` = Karlsruhe, `3` = Freiburg, `4` = Tübingen).
- Stellen 4–5: Stadt- oder Landkreis (z. B. `08231000` = Stadtkreis Pforzheim, `08236040` = Mühlacker im Enzkreis).
- Stellen 6–8: Kennziffer der Gemeinde.

## Kapitel 1.3: Definition Wohnungsbestand & Durchschnittliche Wohnungsgröße
Die Kennzahl **Durchschnittliche Wohnungsgröße in m²** (`avg_apartment_sqm`) entstammt der amtlichen Fortschreibung des Gebäude- und Wohnungsbestands auf Basis des Zensus durch das Statistische Landesamt Baden-Württemberg:
- **Formel:** Gesamtwohnfläche aller Wohnungen in Wohn- und Nichtwohngebäuden geteilt durch die Gesamtzahl der Wohneinheiten in der jeweiligen Gemeinde.
- **Wichtige Interpretationsgrenze für Investoren:** In Groß- und Universitätsstädten (z. B. Stuttgart `78,4 m²`, Mannheim `77,9 m²`, Freiburg `79,1 m²`, Heidelberg `80,5 m²`, Tübingen `81,6 m²`) senkt der hohe Anteil an 1- bis 2-Zimmer-Mietwohnungen den Mittelwert deutlich ab. In ländlichen Räumen und Eigenheimgemeinden (z. B. Ostalbkreis/Aalen `94,8 m²`, Nordschwarzwald/Alpirsbach `102,1 m²`) treibt ein hoher Bestand an freistehenden Ein- und Zweifamilienhäusern den Durchschnittswert nach oben. Ein hoher Durchschnittswert bedeutet dort **nicht**, dass Geschosswohnungen größer vermietet werden, sondern dass Geschosswohnungsbau im Bestand unterrepräsentiert ist.
- **Stichtagsverzögerung (Reporting Lag):** Amtliche Bestandsdaten weisen systembedingt einen Veröffentlichungsverzug von rund 6 bis 18 Monaten gegenüber dem aktuellen Quartal auf.

## Kapitel 1.4: Mobilitätsindikatoren & ÖPNV-Güteklassen (NVBW / MobiData BW)
Die Bewertung der Verkehrs- und Schienenanbindung kombiniert drei offene Datenquellen von MobiData BW und dem Verkehrsministerium BW:
1. **SPNV- und ÖPNV-Haltestellen & Abfahrtsdichte:** Anzahl regulärer Werktagsabfahrten im Schienenpersonennah- und -fernverkehr (`ICE`, `IC`, `IRE`, `RE`, `RB`, `S-Bahn`, `Stadtbahn`).
2. **ÖPNV-Güteklassen (A bis F nach NVBW-Methodik):**
   - **Klasse A (Sehr gute Erschließung):** Fern-/Regionalbahnhof oder dichter Stadtbahn-/S-Bahn-Takt ($\le$ 10 Min.) in maximal 300–500 m Luftlinie. Ideal für stellplatzreduzierten Neubau und Pendler-Zielgruppen.
   - **Klasse B (Gute Erschließung):** S-Bahn-/Regionalbahnhof im 15–30-Minuten-Takt oder dichter Stadtbusknoten.
   - **Klasse C bis D (Basiserschließung):** Stundentakt Regionalbahn oder Bus-Grundangebot; hohe PKW-Abhängigkeit der Mieter.
   - **Klasse E bis F (Geringe/keine Schienenerschließung):** Kein eigener SPNV-Anschluss im Ort (z. B. Todtmoos); Vermietbarkeit an bahnabhängige Berufspendler stark eingeschränkt.
3. **Straßenverkehrszählung (DTV – Durchschnittliche Tägliche Verkehrsstärke in Kfz/24h) & E-Ladeinfrastruktur:** Hohe DTV-Werte (> 35.000 Kfz/24h) erhöhen die Sichtbarkeit und Frequenz für Einzelhandel/Gewerbe, bedeuten für reines Wohnen an Hauptachsen jedoch potenzielle Lärmschutzauflagen (Schallschutzfenster nach DIN 4109).

## Kapitel 1.5: Lizenzrecht für kommerzielle Kunden-Exposés
Offene Datensätze auf `daten.bw` und `MobiData BW` stehen überwiegend unter der **Datenlizenz Deutschland – Namensnennung – Version 2.0 (`dl-de/by-2-0`)** oder CC BY 4.0:
- **Kommerzielle Nutzung:** Ausdrücklich erlaubt! Gewerbemakler, Immobilienfonds und PropTech-Startups dürfen die Kennzahlen und abgeleiteten Analysen kommerziell in Kunden-Exposés und Investment-Memoranden verwenden.
- **Pflichtangabe (Quellenvermerk):** Jede Nutzung erfordert die Nennung des Datenbereitstellers (z. B. *Statistisches Landesamt Baden-Württemberg / daten.bw* bzw. *MobiData BW / NVBW*), der Lizenz (`dl-de/by-2-0`) sowie einen Hinweis auf eigene Bearbeitungen/Aggregationen.
- **Datenschutzgrenze:** Personenbezogene Daten (konkrete Eigentümernamen im Grundbuch, individuelle Ist-Mietverträge einzelner Haushalte oder Bonitätsdaten) sind gesetzlich geschützt und **niemals** Bestandteil offener Verwaltungsdaten.
