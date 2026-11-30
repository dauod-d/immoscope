---
name: risk-and-limitations-check
description: Prüft jede Anfrage auf geografische Systemgrenzen (Landesgrenze BW), Datenschutz, Mehrdeutigkeit und strukturelle Standortrisiken.
---

# Skill: Red-Flag-, Boundary- & Limitations-Audit

Führe diesen Sicherheits- und Qualitäts-Check vor jeder abschließenden Empfehlung durch.

## 1. Harte Abbruch- & Warnkriterien (Boundary Checks)

- **Bundesland-Check (`AGS` muss mit `08` beginnen):**
  - Liegt der angefragte Ort außerhalb Baden-Württembergs (z. B. München, Frankfurt, Neu-Ulm in Bayern, Ludwigshafen in Rheinland-Pfalz, Basel in der Schweiz), **darfst du keine BW-Zahlen erfinden**. Erkläre präzise, dass `daten.bw` ausschließlich die 1.101 Gemeinden Baden-Württembergs (`AGS 08xxxxxx`) umfasst. Bei Doppelstädten (z. B. *Ulm / Neu-Ulm*) analysiere den BW-Teil vollständig und weise den Nachbarteil sauber als anderes Bundesland aus.
- **Mehrdeutige Straßenangabe ohne Ort/PLZ:**
  - Bei Eingaben wie *"Hauptstraße 1"* oder *"Bahnhofstraße 5"* ohne Stadt oder Postleitzahl **rate niemals eine zufällige Stadt**. Fordere den Nutzer höflich auf, PLZ oder Gemeindenamen in Baden-Württemberg zu ergänzen.
- **Datenschutz & Grundbuchgeheimnis (DSGVO):**
  - Anfragen nach privaten Eigentümernamen, individuellen Mietverträgen oder Bewohnerdaten einzelner Hausnummern sind strikt abzulehnen (Verweis auf DSGVO & Umfang offener Verwaltungsdaten).
- **Keine Rendite- oder Wertsteigerungsgarantien:**
  - Gib niemals verbindliche Finanz- oder Renditegarantien für die Zukunft ab. Formuliere stets als datengestützte Entscheidungsgrundlage, nicht als Rechts-, Steuer- oder Anlageberatung.

## 2. Fachliche Red-Flags im Standortbericht markieren
- **Kein Schienenanschluss (`daily_rail_departures == 0`):** Explizite Warnung aussprechen, falls die Zielgruppe Berufspendler ohne PKW oder Studierende umfasst (z. B. Todtmoos).
- **Demografischer Rückgang (`pop_growth_5y_pct < 0`):** Warnung vor langfristigem Leerstandsrisiko in peripheren Lagen.
- **Methodischer Hinweis:** Erinnere den Investor daran, dass Demografie- und Wohnflächenwerte auf Gemeindeebene (`AGS`) gemessen werden und eine Objektbesichtigung der Mikrolage (Lärm, Gebäudeenergetik, Hausgeld) nicht ersetzen.
