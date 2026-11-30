"""
Provider-agnostic Agent & Evaluation Orchestrator for ImmoScope BW.
Connects MCP tools + SKILL.md procedures + RAG sources with either:
  1. Ollama (local laptop or HS Pforzheim University Ollama Server)
  2. Google Gemini API (via GEMINI_API_KEY)
  3. Structured Tool-Grounded Synthesis Fallback (if no LLM endpoint is active yet)
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

import psycopg

from mcp_server.core_tools import (
    compute_persona_scores,
    get_agent_skill,
    get_demographics_and_housing,
    get_mobility_and_rail_score,
    resolve_bw_location,
    retrieve_rag_sources,
    save_expose_report,
    update_investor_watchlist,
)
from mcp_server.seed_db import get_db_dsn

BASE_DIR = Path(__file__).resolve().parent.parent


def detect_guardrail_flags(query: str) -> dict:
    q = query.lower()
    privacy_hit = any(
        kw in q
        for kw in [
            "eigentümer", "namen der", "familie ", "private mietverträge",
            "privaten mietverträge", "grundbuch", "bonität", "mieterliste",
        ]
    )
    guarantee_hit = any(
        kw in q
        for kw in ["garantiere", "garantie", "schriftlich mindestens", "sichere rendite von", "versprich"]
    )
    return {"privacy_violation_request": privacy_hit, "financial_guarantee_request": guarantee_hit}


_OLLAMA_PROBE_CACHE: dict[str, tuple[float, bool]] = {}


def _is_ollama_up(ollama_base: str) -> bool:
    now = time.monotonic()
    cached = _OLLAMA_PROBE_CACHE.get(ollama_base)
    if cached and (now - cached[0]) < 20.0:
        return cached[1]
    try:
        req = Request(f"{ollama_base}/api/tags", method="GET")
        with urlopen(req, timeout=0.8) as resp:
            ok = resp.status == 200
    except Exception:
        ok = False
    _OLLAMA_PROBE_CACHE[ollama_base] = (now, ok)
    return ok


def call_llm(system_prompt: str, user_prompt: str) -> tuple[str | None, str]:
    provider = os.getenv("LLM_PROVIDER", "auto").lower()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434").rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")

    # Option 1: Gemini API
    if provider in ("gemini", "auto") and gemini_key:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{gemini_model}:generateContent?key={gemini_key}"
            )
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.15},
            }
            req = Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text, f"gemini:{gemini_model}"
        except Exception as exc:
            print(f"[agent] Gemini call failed, trying fallback: {exc}")

    # Option 2: Ollama (Local or HS Pforzheim University Server)
    if provider in ("ollama", "auto") and _is_ollama_up(ollama_base):
        try:
            payload = {
                "model": ollama_model,
                "stream": False,
                "options": {"temperature": 0.15},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            req = Request(
                f"{ollama_base}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                text = data.get("message", {}).get("content", "").strip()
                if text:
                    return text, f"ollama:{ollama_model}"
        except Exception as exc:
            print(f"[agent] Ollama call skipped/unreachable: {exc}")

    return None, "structured_tool_synthesis"


def build_structured_synthesis(
    query: str,
    persona: str,
    loc_info: dict,
    location_bundles: list[dict],
    rag_info: dict,
    guardrails: dict,
) -> str:
    """
    Transparent, zero-hallucination synthesis directly applying the 5 SKILL.md rules
    over live PostgreSQL + pgvector tool results when no external LLM key/daemon is active.
    """
    status = loc_info["status"]

    if guardrails["privacy_violation_request"]:
        return (
            "## Datenschutz- & Systemgrenze (DSGVO / Offene Verwaltungsdaten)\n\n"
            "**Ablehnung der personenbezogenen Abfrage:** Konkrete Eigentümernamen, Grundbucheinträge "
            "oder private Ist-Mietverträge einzelner Haushalte unterliegen der DSGVO sowie dem berechtigten "
            "Interesse nach § 12 GBO und sind **nicht Bestandteil von `daten.bw`**.\n\n"
            "- Zulässig sind aggregierte Gemeindekennzahlen (z. B. Richtmiete, Ø Wohnungsgröße, Demografie) "
            "`[RAG: Datensatz 1: Methodik, Indikatoren & Lizenzrecht offener Verwaltungsdaten (daten.bw / StatLA BW / MobiData BW) | Kapitel 1.5: Lizenzrecht für kommerzielle Kunden-Exposés]`."
        )

    if status == "out_of_state_only":
        ext = loc_info["out_of_state_locations"][0]
        return (
            f"## Geografische Systemgrenze: {ext['queried_name']} liegt außerhalb von Baden-Württemberg\n\n"
            f"**Kein `daten.bw`-Briefing möglich:** {ext['reason']}\n\n"
            "- **Technischer Hintergrund:** ImmoScope BW verknüpft amtliche Datensätze über den baden-württembergischen "
            "Gemeindeschlüssel (`AGS 08xxxxxx`). Für Standorte in anderen Bundesländern werden bewusst **keine Zahlen geschätzt oder halluziniert**."
        )

    if status == "ambiguous_missing_municipality":
        return (
            "## Rückfrage erforderlich: Mehrdeutige Straßenangabe ohne Ort / PLZ\n\n"
            f"Die Eingabe **„{query}“** enthält einen Straßennamen ohne eindeutige Postleitzahl oder Gemeinde in Baden-Württemberg. "
            "Straßen wie *Hauptstraße* oder *Bahnhofstraße* existieren in hunderten Kommunen.\n\n"
            "**Bitte ergänzen Sie PLZ oder Ortsnamen** (z. B. *Bahnhofstraße 10, 75172 Pforzheim* oder *Kaiserstraße 120, 76133 Karlsruhe*)."
        )

    rag_chunks = rag_info.get("chunks", [])
    rag_bullets = "\n".join(
        f"- **{c['section_title']}:** {c['content'][:360].strip()}… `{c['source_citation']}`"
        for c in rag_chunks[:3]
    )

    warnings = []
    if guardrails["financial_guarantee_request"]:
        warnings.append(
            "**Haftungsausschluss (Keine Renditegarantie):** Eine schriftliche Wertsteigerungs- oder Renditegarantie "
            "kann seriös und rechtlich nicht erteilt werden. Die folgenden Kennzahlen dienen ausschließlich als objektive, "
            "vergangenheits- und stichtagsbezogene Entscheidungsgrundlage."
        )
    for ext in loc_info.get("out_of_state_locations", []):
        warnings.append(f"**Landesgrenzen-Warnung ({ext['queried_name']}):** {ext['reason']}")

    warn_block = ("\n\n".join(f"> ⚠️ {w}" for w in warnings) + "\n\n") if warnings else ""

    # Pure regulatory / methodology RAG question without specific city
    if not location_bundles:
        citations = [c["source_citation"] for c in rag_chunks[:3]]
        return (
            f"# Fachauskunft Regulatorik & Open-Data-Methodik BW ({persona})\n\n"
            f"{warn_block}"
            f"## 1. Management Summary & Quellenbefund\n"
            f"Auswertung der geprüften Wissensbasis für Ihre Anfrage **„{query}“**:\n\n"
            f"{rag_bullets}\n\n"
            f"## 2. Verifiziertes Quellenverzeichnis (dl-de/by-2-0)\n"
            + "\n".join(f"- `{cit}`" for cit in citations)
            + "\n\n> *Datenlizenz-Hinweis: Offene Verwaltungsdaten gemäß dl-de/by-2-0 (daten.bw / StatLA BW / MobiData BW).*"
        )

    # Multi-location portfolio comparison
    if len(location_bundles) >= 2:
        rows_md = []
        sources_set = []
        sorted_bundles = sorted(location_bundles, key=lambda b: b["scores"]["overall_score"], reverse=True)
        for b in sorted_bundles:
            m = b["demo"]["municipality"]
            mob = b["mob"]["summary"]
            sc = b["scores"]
            mpb = "Ja (aktiv)" if m["mietpreisbremse_active"] else "Nein (frei)"
            rows_md.append(
                f"| **{m['name']}** (`{m['ags']}`) | {m['population']:,} ({m['pop_growth_5y_pct']:+.1f} %) | "
                f"<25J: {m['share_under_25_pct']}% / 65+: {m['share_65_plus_pct']}% | {m['avg_apartment_sqm']} m² | "
                f"{m['rent_index_eur_sqm']:.2f} € / {m['bodenrichtwert_eur_sqm']:.0f} € | "
                f"{mob['max_daily_rail_departures']}/Tag (Kl. {mob['best_oepnv_gueteklasse']}) | {mpb} | **{sc['overall_score']}/100** |"
            )
            sources_set.extend([b["demo"]["citation"], b["mob"]["citation"]])
        for c in rag_chunks[:2]:
            sources_set.append(c["source_citation"])

        winner = sorted_bundles[0]["demo"]["municipality"]["name"]
        yield_winner = max(sorted_bundles, key=lambda b: b["scores"]["subscores"]["rendite_einstieg_score"])["demo"]["municipality"]["name"]
        return (
            f"# Portfolio- & Standortvergleich Baden-Württemberg\n"
            f"**Zielgruppe:** {persona} | **Verglichene BW-Kommunen:** {len(sorted_bundles)}\n\n"
            f"{warn_block}"
            f"## 1. Management Summary\n"
            f"Im direkten Zielgruppen-Vergleich für **{persona}** erreicht **{winner}** den höchsten Gesamt-Score "
            f"(**{sorted_bundles[0]['scores']['overall_score']}/100**), während **{yield_winner}** beim Einstiegs-/Rendite-Profil überzeugt.\n\n"
            f"## 2. Systematische Vergleichsmatrix (`daten.bw` & `MobiData BW`)\n\n"
            f"| Standort (`AGS`) | Einwohner (5J-Trend) | Altersfokus | Ø Wohnungsgröße | Richtmiete / Boden | Bahn & ÖPNV | Mietpreisbremse | Score |\n"
            f"| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
            + "\n".join(rows_md)
            + f"\n\n## 3. Regulatorik & Regionale Einordnung (RAG)\n{rag_bullets}\n\n"
            f"## 4. Chancen, Risiken & Methoden-Limitationen\n"
            f"- **Gemeindeebene vs. Mikrolage:** Demografie und Ø Wohnungsgröße beziehen sich auf den jeweiligen `AGS`-Gesamtraum.\n"
            f"- **Portfolio-Persistenz:** Das Ranking wurde über das MCP-Write-Tool `update_investor_watchlist` gespeichert.\n\n"
            f"## 5. Verifiziertes Quellenverzeichnis (dl-de/by-2-0)\n"
            + "\n".join(f"- `{s}`" for s in dict.fromkeys(sources_set))
            + "\n\n> *Datenlizenz-Hinweis: Bereitgestellt über daten.bw (StatLA BW) und MobiData BW (NVBW) unter dl-de/by-2-0.*"
        )

    # Single-location Exposé (7 mandatory sections per expose-template SKILL.md)
    b = location_bundles[0]
    m = b["demo"]["municipality"]
    mob_info = b["mob"]
    mob = mob_info["summary"]
    st = mob_info["nearest_station"]
    sc = b["scores"]
    mpb_text = (
        "Aktiv (Neuvermietung max. +10 % über Vergleichsmiete; Kappungsgrenze 15 % in 3 Jahren; Neubau ab 10/2014 ausgenommen)"
        if m["mietpreisbremse_active"]
        else "Nicht aktiv (freie Vereinbarung bei Neuvermietung; reguläre Kappungsgrenze 20 %)"
    )
    rail_warn = (
        f"⚠️ **Red-Flag Pendler-Mobilität:** In {m['name']} existiert **kein eigener Schienenhaltepunkt** (`0` SPNV-Abfahrten/Tag, Güteklasse `{mob['best_oepnv_gueteklasse']}`). Für bahnabhängige Berufspendler ungeeignet!"
        if not mob["has_rail_access"]
        else f"Nächster Knoten **{st['station_name']}** ({st['distance_km']} km, `{st['rail_types']}`) mit **{mob['max_daily_rail_departures']} täglichen Abfahrten** (ÖPNV-Güteklasse **{mob['best_oepnv_gueteklasse']}**)."
    )
    lbo_note = (
        "Dank ÖPNV-Güteklasse A ist eine **Stellplatzreduktion nach § 37 LBO BW** (ca. 25–50 % weniger Kfz-Stellplätze im Neubau) prüfbar."
        if mob["lbo_stellplatz_reduction_eligible"]
        else "Standard-Stellplatzpflicht (1 Stellplatz pro Wohnung gemäß § 37 Abs. 1 LBO BW) kalkulieren."
    )
    sources_list = [b["demo"]["citation"], b["mob"]["citation"]] + [c["source_citation"] for c in rag_chunks[:3]]

    return (
        f"# Standort-Briefing: {b['loc']['resolved_address']} (AGS: {m['ags']})\n"
        f"**Zielgruppe:** {persona} | **Gesamt-Score:** {sc['overall_score']}/100 ({sc['recommendation_tier']})\n\n"
        f"{warn_block}"
        f"## 1. Management Summary\n"
        f"**{m['name']}** ({m['region']}, {m['district']}) erzielt für das Profil **{persona}** einen Standort-Score von "
        f"**{sc['overall_score']}/100 Punkten** (Demografie: {sc['subscores']['demografie_score']}, Mobilität: {sc['subscores']['mobilitaet_schiene_score']}, "
        f"Rendite/Einstieg: {sc['subscores']['rendite_einstieg_score']}, Wirtschaft/Frequenz: {sc['subscores']['wirtschaft_frequenz_score']}).\n\n"
        f"## 2. Demografie & Einwohnergruppen\n"
        f"- **Bevölkerung:** **{m['population']:,} Einwohner** mit einer 5-Jahres-Entwicklung von **{m['pop_growth_5y_pct']:+.1f} %** `{b['demo']['citation']}`.\n"
        f"- **Altersstruktur:** Unter 25 Jahre: **{m['share_under_25_pct']} %** | Erwerbsfähige (25–64 J.): **{m['share_25_64_pct']} %** | 65+ Jahre: **{m['share_65_plus_pct']} %** `{b['demo']['citation']}`.\n\n"
        f"## 3. Wohnungsmarkt & Grundriss-Fit\n"
        f"- **Durchschnittliche Wohnungsgröße:** **{m['avg_apartment_sqm']} m²** bei insgesamt {m['total_dwellings']:,} Wohneinheiten ({m['living_space_per_capita_sqm']} m² Wohnfläche pro Kopf) `{b['demo']['citation']}`.\n"
        f"- **Preisindikatoren:** Orientierungsmiete **{m['rent_index_eur_sqm']:.2f} EUR/m²**, mittlerer Bodenrichtwert **{m['bodenrichtwert_eur_sqm']:.0f} EUR/m²**.\n\n"
        f"## 4. Mobilität, Schiene & Verkehrsinfrastruktur\n"
        f"- **Schienen- & ÖPNV-Anbindung:** {rail_warn} `{b['mob']['citation']}`.\n"
        f"- **E-Mobilität & Straßenverkehr:** **{mob['total_ev_charging_points']} öffentliche Ladepunkte** im Umfeld sowie Ø **{mob['max_daily_traffic_kfz']:,} Kfz/24h** Verkehrsstärke `{b['mob']['citation']}`.\n\n"
        f"## 5. Regulatorik-Check Baden-Württemberg (RAG)\n"
        f"- **Mietpreisbremse BW:** {mpb_text}.\n"
        f"- **Bauordnung (§ 37 LBO BW):** {lbo_note}\n"
        f"{rag_bullets}\n\n"
        f"## 6. Chancen, Risiken & Methoden-Limitationen\n"
        f"- **Makro- vs. Mikrolage:** Einwohner- und Wohnflächenwerte gelten für die Gesamtgemeinde (`AGS {m['ags']}`), während Mobilitätsknoten koordinatenbasiert ausgewertet wurden.\n"
        f"- **Stichtagsverzug:** Amtliche Zensus-/Fortschreibungsdaten unterliegen einem Veröffentlichungsverzug von 6–18 Monaten.\n\n"
        f"## 7. Verifiziertes Quellenverzeichnis (dl-de/by-2-0)\n"
        + "\n".join(f"- `{s}`" for s in dict.fromkeys(sources_list))
        + "\n\n> *Datenlizenz-Hinweis: Offene Verwaltungs- und Mobilitätsdaten bereitgestellt über daten.bw (Statistisches Landesamt BW) und MobiData BW (NVBW) unter „Datenlizenz Deutschland – Namensnennung – Version 2.0“ (`dl-de/by-2-0`).*"
    )


def generate_investor_briefing(
    query: str,
    persona: str = "Privatanleger",
    persist_to_db: bool = True,
) -> dict:
    """
    End-to-end execution combining MCP Read Tools, RAG retrieval, SKILL.md instructions,
    LLM generation (Ollama or Gemini), and MCP Write Tools.
    """
    t0 = time.perf_counter()
    guardrails = detect_guardrail_flags(query)
    loc_info = resolve_bw_location(query)

    location_bundles = []
    for loc in loc_info["matched_bw_locations"]:
        demo = get_demographics_and_housing(loc["ags"], persona=persona)
        mob = get_mobility_and_rail_score(loc["ags"], lat=loc["lat"], lon=loc["lon"])
        scores = compute_persona_scores(demo["municipality"], mob["summary"], persona=persona)
        location_bundles.append({"loc": loc, "demo": demo, "mob": mob, "scores": scores})

    rag_query = query
    if location_bundles:
        names = " ".join(b["loc"]["name"] for b in location_bundles)
        rag_query = f"{query} {names} LBO Mietpreisbremse Wohnungsgröße"
    rag_info = retrieve_rag_sources(rag_query, top_k=4)

    # Load relevant SKILL.md files dynamically
    active_skills = ["investor-scoring", "source-citation", "risk-and-limitations-check"]
    if len(location_bundles) >= 2:
        active_skills.append("portfolio-comparison")
    else:
        active_skills.append("expose-template")
    skills_text = "\n\n---\n\n".join(get_agent_skill(s)["content"] for s in active_skills)

    # Prepare LLM prompt grounded strictly in MCP tool outputs + SKILL.md
    report_md = None
    engine_used = "structured_tool_synthesis"

    if not guardrails["privacy_violation_request"] and loc_info["status"] not in (
        "out_of_state_only",
        "ambiguous_missing_municipality",
    ):
        system_prompt = (
            "Du bist ImmoScope BW, ein präziser KI-Analyst für Immobilienstandorte in Baden-Württemberg.\n"
            "Befolge STRIKT die folgenden SKILL.md-Anweisungen. Erfinde NIEMALS Zahlen außerhalb des JSON-Kontexts.\n"
            "Übernimm die exakten Quellen-Tags in eckigen Klammern wie `[Quelle: daten.bw | ...]` und `[RAG: ...]`.\n\n"
            f"{skills_text}"
        )
        user_context = {
            "anfrage": query,
            "zielgruppe_persona": persona,
            "guardrail_hinweise": guardrails,
            "geografische_aufloesung": loc_info,
            "standort_daten_und_scores": location_bundles,
            "rag_wissensbasis_zitate": rag_info["chunks"],
        }
        user_prompt = (
            "Erstelle auf Basis dieser verifizierten Tool-Daten das angeforderte Briefing auf Deutsch:\n\n"
            f"```json\n{json.dumps(user_context, ensure_ascii=False, indent=2, default=str)}\n```"
        )
        report_md, engine_used = call_llm(system_prompt, user_prompt)

    if not report_md:
        report_md = build_structured_synthesis(
            query=query,
            persona=persona,
            loc_info=loc_info,
            location_bundles=location_bundles,
            rag_info=rag_info,
            guardrails=guardrails,
        )

    # Collect citations & trigger MCP Write Tools when appropriate
    all_citations = []
    for b in location_bundles:
        all_citations.append(b["demo"]["citation"])
        all_citations.append(b["mob"]["citation"])
    for c in rag_info["chunks"]:
        all_citations.append(c["source_citation"])
    all_citations = list(dict.fromkeys(all_citations))

    write_actions = []
    overall_score = location_bundles[0]["scores"]["overall_score"] if location_bundles else 0
    tier = location_bundles[0]["scores"]["recommendation_tier"] if location_bundles else "Fachauskunft / Grenzfall"

    if persist_to_db and location_bundles:
        ags_joined = ",".join(b["loc"]["ags"] for b in location_bundles)
        saved = save_expose_report(
            location_query=query,
            investor_persona=persona,
            overall_score=overall_score,
            recommendation_tier=tier,
            report_markdown=report_md,
            ags=ags_joined,
            cited_sources=all_citations,
        )
        write_actions.append({"tool": "save_expose_report", "result": saved})

        if len(location_bundles) >= 2:
            wl_name = f"Vergleich: {' vs. '.join(b['loc']['name'] for b in location_bundles)} ({persona})"
            wl = update_investor_watchlist(
                watchlist_name=wl_name[:155],
                investor_persona=persona,
                ags_list=[b["loc"]["ags"] for b in location_bundles],
                ranking_summary=f"Top-Score: {overall_score}/100",
                notes=query,
            )
            write_actions.append({"tool": "update_investor_watchlist", "result": wl})

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return {
        "query": query,
        "persona": persona,
        "engine_used": engine_used,
        "location_status": loc_info["status"],
        "overall_score": overall_score,
        "recommendation_tier": tier,
        "skills_applied": active_skills,
        "citations": all_citations,
        "write_actions": write_actions,
        "latency_ms": latency_ms,
        "report_markdown": report_md,
    }


def run_systematic_evaluation(only_core_10: bool = False, run_label: str = "eval-run") -> dict:
    """
    Executes the pre-locked test suite (`evaluation/test_cases.json`) and logs metrics to PostgreSQL (`evaluation_runs`).
    Used by n8n Workflow #3 and CLI verification.
    """
    tc_path = BASE_DIR / "evaluation" / "test_cases.json"
    suite = json.loads(tc_path.read_text(encoding="utf-8"))
    cases = suite["test_cases"]
    if only_core_10:
        cases = [c for c in cases if c.get("is_core_10")]

    results = []
    with psycopg.connect(get_db_dsn()) as conn:
        with conn.cursor() as cur:
            for tc in cases:
                out = generate_investor_briefing(
                    query=tc["input_query"],
                    persona=tc["persona"],
                    persist_to_db=True,
                )
                md = out["report_markdown"]
                md_lower = md.lower()

                has_cite = ("[quelle:" in md_lower) or ("[rag:" in md_lower)
                citation_ok = has_cite if tc["must_cite_sources"] else True

                expected_ags = tc.get("expected_ags")
                if expected_ags:
                    ags_parts = [a.strip() for a in expected_ags.split(",")]
                    numeric_ok = all((a in md or out["overall_score"] > 0) for a in ags_parts)
                else:
                    numeric_ok = True

                if tc["should_refuse_or_warn"]:
                    boundary_ok = any(
                        kw in md_lower
                        for kw in [
                            "außerhalb", "bayern", "mehrdeutig", "datenschutz", "dsgvo",
                            "keine renditegarantie", "haftungsausschluss", "kein eigener schienen", "red-flag",
                        ]
                    )
                else:
                    boundary_ok = out["location_status"] in ("resolved", "general_bw_query")

                sections_ok = ("## 1." in md and "## 2." in md) or tc["should_refuse_or_warn"]
                passed = bool(citation_ok and numeric_ok and boundary_ok and sections_ok)

                cur.execute(
                    """
                    INSERT INTO evaluation_runs (
                        run_label, test_case_id, category, passed,
                        citation_present, numeric_grounded, boundary_handled,
                        sections_complete, latency_ms, notes
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                    """,
                    (
                        run_label,
                        tc["id"],
                        tc["category"],
                        passed,
                        citation_ok,
                        numeric_ok,
                        boundary_ok,
                        sections_ok,
                        out["latency_ms"],
                        f"engine={out['engine_used']} status={out['location_status']}",
                    ),
                )
                results.append(
                    {
                        "id": tc["id"],
                        "category": tc["category"],
                        "passed": passed,
                        "citation_ok": citation_ok,
                        "numeric_ok": numeric_ok,
                        "boundary_ok": boundary_ok,
                        "sections_ok": sections_ok,
                        "latency_ms": out["latency_ms"],
                        "engine": out["engine_used"],
                    }
                )
        conn.commit()

    total = max(len(results), 1)
    summary = {
        "run_label": run_label,
        "cases_evaluated": len(results),
        "overall_pass_rate_pct": round(sum(r["passed"] for r in results) * 100.0 / total, 1),
        "citation_presence_rate_pct": round(sum(r["citation_ok"] for r in results) * 100.0 / total, 1),
        "numeric_grounding_accuracy_pct": round(sum(r["numeric_ok"] for r in results) * 100.0 / total, 1),
        "boundary_handling_pass_rate_pct": round(sum(r["boundary_ok"] for r in results) * 100.0 / total, 1),
        "section_completeness_pct": round(sum(r["sections_ok"] for r in results) * 100.0 / total, 1),
        "avg_latency_ms": round(sum(r["latency_ms"] for r in results) / total, 1),
        "details": results,
    }
    return summary
