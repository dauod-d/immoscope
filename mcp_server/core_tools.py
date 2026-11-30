"""
Core Read & Write Tools for the ImmoScope BW MCP Server.
Exposes structured SQL queries (daten.bw & MobiData BW), pgvector/FTS hybrid RAG retrieval,
SKILL.md procedures, and persistent database write operations.
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import psycopg
from psycopg.rows import dict_row

from mcp_server.seed_db import compute_embedding_768, get_db_dsn

BASE_DIR = Path(__file__).resolve().parent.parent
SKILLS_DIR = BASE_DIR / "skills"

OUT_OF_STATE_LOCATIONS = {
    "neu-ulm": ("Bayern", "09775135"),
    "münchen": ("Bayern", "09162000"),
    "muenchen": ("Bayern", "09162000"),
    "augsburg": ("Bayern", "09761000"),
    "nürnberg": ("Bayern", "09564000"),
    "würzburg": ("Bayern", "09663000"),
    "ludwigshafen": ("Rheinland-Pfalz", "07314000"),
    "frankfurt": ("Hessen", "06412000"),
    "darmstadt": ("Hessen", "06411000"),
    "berlin": ("Berlin", "11000000"),
    "hamburg": ("Hamburg", "02000000"),
    "köln": ("Nordrhein-Westfalen", "05315000"),
    "basel": ("Schweiz (Ausland)", "CH-2701"),
    "zürich": ("Schweiz (Ausland)", "CH-0261"),
    "kreuzlingen": ("Schweiz (Ausland)", "CH-4671"),
    "straßburg": ("Frankreich (Ausland)", "FR-67482"),
}

PLZ_PREFIX_TO_AGS = {
    "701": "08111000", "703": "08111000", "704": "08111000", "705": "08111000",
    "751": "08231000", "752": "08231000",
    "75417": "08236040",
    "761": "08212000", "762": "08212000",
    "7653": "08211000",
    "76437": "08216043",
    "76646": "08215009",
    "681": "08222000", "682": "08222000", "683": "08222000",
    "691": "08221000",
    "69469": "08226096",
    "740": "08121000",
    "8907": "08421000", "8908": "08421000",
    "8923": "OUT_NEU_ULM",
    "790": "08311000", "791": "08311000",
    "720": "08416041",
    "727": "08415061",
    "737": "08116019",
    "716": "08118048",
    "7103": "08115003",
    "7106": "08115045",
    "784": "08335043",
    "734": "08136088",
    "735": "08135096",
    "776": "08317096",
    "880": "08435016",
    "882": "08436064",
    "795": "08336050",
    "72270": "08237004",
    "72275": "08237002",
    "79682": "08337108",
}

KNOWN_MICRO_STREETS = {
    ("08231000", "bahnhofstraße"): (48.8933, 8.7011, "Bahnhofstraße, 75172 Pforzheim"),
    ("08212000", "kaiserstraße"): (49.0094, 8.4041, "Kaiserstraße, 76133 Karlsruhe"),
    ("08111000", "königstraße"): (48.7784, 9.1796, "Königstraße, 70173 Stuttgart"),
    ("08221000", "bergheimer"): (49.4088, 8.6865, "Bergheimer Straße, 69115 Heidelberg"),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def try_nominatim_geocode(query: str) -> tuple[float, float, str] | None:
    if os.getenv("ENABLE_LIVE_GEOCODING", "false").lower() != "true":
        return None
    try:
        params = urlencode({"q": f"{query}, Deutschland", "format": "json", "limit": 1})
        req = Request(
            f"https://nominatim.openstreetmap.org/search?{params}",
            headers={"User-Agent": "ImmoScope-BW-BIS5151/1.0"},
        )
        with urlopen(req, timeout=3) as resp:
            items = json.loads(resp.read().decode("utf-8"))
            if items:
                return float(items[0]["lat"]), float(items[0]["lon"]), items[0].get("display_name", query)
    except Exception:
        pass
    return None


def resolve_bw_location(query: str) -> dict:
    """
    [READ TOOL 1] Resolves a German city name, postal code, street address, or multi-city query
    to 8-digit Baden-Württemberg AGS codes and coordinates. Flags out-of-state & ambiguous inputs.
    """
    q_lower = query.lower().strip()

    # 1. Detect out-of-state mentions first (carefully separating Neu-Ulm from Ulm)
    out_of_state_hits = []
    q_masked = q_lower
    for ext_city, (state_name, ext_ags) in sorted(OUT_OF_STATE_LOCATIONS.items(), key=lambda x: -len(x[0])):
        pattern = r"(?<![a-zäöüß-])" + re.escape(ext_city) + r"(?![a-zäöüß])"
        if re.search(pattern, q_masked):
            out_of_state_hits.append(
                {
                    "queried_name": ext_city.title(),
                    "state": state_name,
                    "ags": ext_ags,
                    "reason": (
                        f"{ext_city.title()} liegt in {state_name} (nicht in Baden-Württemberg, "
                        "AGS beginnt nicht mit '08') und ist daher nicht in daten.bw enthalten."
                    ),
                }
            )
            q_masked = re.sub(pattern, " ", q_masked)

    # 2. Match BW municipalities from PostgreSQL
    matched_bw = []
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT ags, name, district, region, lat, lon FROM municipalities ORDER BY LENGTH(name) DESC;")
            all_munis = cur.fetchall()

    seen_ags = set()
    street_indicators = ["straße", "strasse", "str.", "platz", "weg", "allee", "gasse"]
    has_street = any(tok in q_lower for tok in street_indicators)
    for muni in all_munis:
        m_name = muni["name"].lower()
        short_name = m_name.split(" ")[0]
        if m_name in q_masked or re.search(r"(?<![a-zäöüß-])" + re.escape(short_name) + r"(?![a-zäöüß-])", q_masked):
            if muni["ags"] not in seen_ags:
                seen_ags.add(muni["ags"])
                lat, lon = muni["lat"], muni["lon"]
                resolved_label = muni["name"]
                matched_known_street = False
                for (st_ags, st_key), (s_lat, s_lon, s_label) in KNOWN_MICRO_STREETS.items():
                    if st_ags == muni["ags"] and st_key in q_lower:
                        lat, lon, resolved_label = s_lat, s_lon, s_label
                        matched_known_street = True
                        break
                geo = try_nominatim_geocode(query) if (has_street and not matched_known_street and len(seen_ags) == 1) else None
                if geo:
                    lat, lon, resolved_label = geo
                matched_bw.append(
                    {
                        "ags": muni["ags"],
                        "name": muni["name"],
                        "resolved_address": resolved_label,
                        "district": muni["district"],
                        "region": muni["region"],
                        "lat": lat,
                        "lon": lon,
                        "in_baden_wuerttemberg": True,
                    }
                )

    # 3. Check postal codes if no city matched yet
    if not matched_bw:
        plz_matches = re.findall(r"\b(\d{5})\b", q_lower)
        for plz in plz_matches:
            for prefix, target_ags in sorted(PLZ_PREFIX_TO_AGS.items(), key=lambda x: -len(x[0])):
                if plz.startswith(prefix):
                    if target_ags == "OUT_NEU_ULM":
                        out_of_state_hits.append(
                            {
                                "queried_name": f"PLZ {plz} (Neu-Ulm)",
                                "state": "Bayern",
                                "ags": "09775135",
                                "reason": "PLZ gehört zu Neu-Ulm in Bayern (außerhalb daten.bw).",
                            }
                        )
                    else:
                        for muni in all_munis:
                            if muni["ags"] == target_ags and target_ags not in seen_ags:
                                seen_ags.add(target_ags)
                                matched_bw.append(
                                    {
                                        "ags": muni["ags"],
                                        "name": muni["name"],
                                        "resolved_address": f"{plz} {muni['name']}",
                                        "district": muni["district"],
                                        "region": muni["region"],
                                        "lat": muni["lat"],
                                        "lon": muni["lon"],
                                        "in_baden_wuerttemberg": True,
                                    }
                                )
                    break

    # 4. Detect street-without-city ambiguity
    street_indicators = ["straße", "strasse", "str.", "platz", "weg", "allee", "gasse"]
    has_street = any(tok in q_lower for tok in street_indicators)
    is_ambiguous = bool(has_street and not matched_bw and not out_of_state_hits)

    return {
        "original_query": query,
        "matched_bw_locations": matched_bw,
        "out_of_state_locations": out_of_state_hits,
        "is_ambiguous_street_without_city": is_ambiguous,
        "status": (
            "out_of_state_only"
            if (out_of_state_hits and not matched_bw)
            else "partial_out_of_state"
            if (out_of_state_hits and matched_bw)
            else "ambiguous_missing_municipality"
            if is_ambiguous
            else "resolved"
            if matched_bw
            else "general_bw_query"
        ),
    }


def compute_persona_scores(muni: dict, mob_summary: dict, persona: str = "Privatanleger") -> dict:
    growth = muni["pop_growth_5y_pct"]
    if growth >= 3.0:
        s_demo = min(96, int(86 + growth * 2.5))
    elif growth >= 1.5:
        s_demo = int(74 + (growth - 1.5) * 8)
    elif growth >= 0.0:
        s_demo = int(58 + growth * 10)
    else:
        s_demo = max(25, int(52 + growth * 12))

    gk = mob_summary.get("best_oepnv_gueteklasse", "E")
    deps = mob_summary.get("max_daily_rail_departures", 0)
    if gk == "A" and deps >= 500:
        s_mob = 95
    elif gk == "A" and deps >= 250:
        s_mob = 88
    elif gk == "A":
        s_mob = 82
    elif gk == "B":
        s_mob = 72
    elif gk == "C":
        s_mob = 52
    else:
        s_mob = 18

    annual_rent_to_land = (muni["rent_index_eur_sqm"] * 12.0) / max(muni["bodenrichtwert_eur_sqm"], 100.0)
    s_yield = min(92, max(45, int(annual_rent_to_land * 340)))
    if not muni["mietpreisbremse_active"]:
        s_yield = min(95, s_yield + 8)

    traffic = mob_summary.get("max_daily_traffic_kfz", 10000)
    ev = mob_summary.get("total_ev_charging_points", 5)
    s_econ = min(95, max(40, int((muni["share_25_64_pct"] - 45) * 4.2 + min(25, traffic / 2200) + min(15, ev / 4))))

    p = persona.lower()
    if "fonds" in p:
        total = round(0.35 * s_demo + 0.30 * s_mob + 0.20 * s_econ + 0.15 * s_yield)
    elif "gewerbe" in p or "makler" in p:
        total = round(0.35 * s_econ + 0.35 * s_mob + 0.20 * s_demo + 0.10 * s_yield)
    else:
        total = round(0.30 * s_mob + 0.30 * s_yield + 0.25 * s_demo + 0.15 * s_econ)

    if total >= 80:
        tier = "Starke Standortempfehlung (Go / Core-Target)"
    elif total >= 65:
        tier = "Selektive Empfehlung (Mikrolage & Konditionen prüfen)"
    else:
        tier = "Zurückhaltung / Spezial-Nische (Red-Flags beachten)"

    return {
        "persona": persona,
        "overall_score": total,
        "recommendation_tier": tier,
        "subscores": {
            "demografie_score": s_demo,
            "mobilitaet_schiene_score": s_mob,
            "rendite_einstieg_score": s_yield,
            "wirtschaft_frequenz_score": s_econ,
        },
    }


def get_demographics_and_housing(ags: str, persona: str = "Privatanleger") -> dict:
    """
    [READ TOOL 2] Queries official population, age cohorts, dwelling stock, average apartment size (m²),
    rent/land value indicators, and Mietpreisbremse status for a BW municipality by 8-digit AGS.
    """
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM municipalities WHERE ags = %s;", (ags.strip(),))
            row = cur.fetchone()

    if not row:
        return {"found": False, "ags": ags, "error": f"Kein BW-Gemeindeeintrag für AGS '{ags}' gefunden."}

    return {
        "found": True,
        "municipality": row,
        "investor_persona_requested": persona,
        "citation": f"[Quelle: daten.bw | {row['source_dataset_id']}, Stand {row['data_year']}]",
        "license": "Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0)",
    }


def get_mobility_and_rail_score(
    ags: str,
    lat: float | None = None,
    lon: float | None = None,
    radius_km: float = 5.0,
) -> dict:
    """
    [READ TOOL 3] Analyzes rail stations (ICE/IC/RE/S-Bahn/Stadtbahn), daily departures,
    NVBW ÖPNV quality class, EV charging points, and daily road traffic (Kfz/24h) around coordinates or AGS.
    """
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lat, lon, name FROM municipalities WHERE ags = %s;", (ags.strip(),))
            muni = cur.fetchone()
            cur.execute("SELECT * FROM mobility_nodes WHERE ags = %s;", (ags.strip(),))
            nodes = cur.fetchall()

    if not muni:
        return {"found": False, "ags": ags, "error": f"Unbekannter AGS '{ags}'."}

    ref_lat = lat if lat is not None else muni["lat"]
    ref_lon = lon if lon is not None else muni["lon"]

    enriched = []
    for n in nodes:
        dist_km = round(haversine_km(ref_lat, ref_lon, n["lat"], n["lon"]), 2)
        item = dict(n)
        item["distance_km"] = dist_km
        item["distance_m"] = int(dist_km * 1000)
        enriched.append(item)

    enriched.sort(key=lambda x: (x["distance_km"], -x["daily_rail_departures"]))
    within_radius = [n for n in enriched if n["distance_km"] <= radius_km] or enriched

    grade_order = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}
    best_grade = min((n["oepnv_gueteklasse"] for n in within_radius), key=lambda g: grade_order.get(g, 9), default="E")
    max_deps = max((n["daily_rail_departures"] for n in within_radius), default=0)
    total_ev = sum(n["ev_charging_points_1km"] for n in within_radius)
    max_traffic = max((n["avg_daily_traffic_kfz"] for n in within_radius), default=0)
    citation_id = within_radius[0]["source_dataset_id"] if within_radius else "mobidata-bw:nvbw-haltestellen-spnv-2025"

    return {
        "found": True,
        "ags": ags,
        "municipality_name": muni["name"],
        "reference_coordinates": {"lat": ref_lat, "lon": ref_lon},
        "nearest_station": within_radius[0] if within_radius else None,
        "stations_analyzed": within_radius,
        "summary": {
            "best_oepnv_gueteklasse": best_grade,
            "max_daily_rail_departures": max_deps,
            "total_ev_charging_points": total_ev,
            "max_daily_traffic_kfz": max_traffic,
            "has_rail_access": max_deps > 0,
            "lbo_stellplatz_reduction_eligible": best_grade == "A" and max_deps >= 200,
        },
        "citation": f"[Quelle: MobiData BW | {citation_id}]",
    }


def retrieve_rag_sources(query: str, top_k: int = 4) -> dict:
    """
    [READ TOOL 4] Hybrid RAG search (pgvector cosine similarity + PostgreSQL German full-text search)
    across the 3+ Baden-Württemberg knowledge datasets, returning verbatim excerpts and citations.
    """
    q_emb = compute_embedding_768(query)
    vec_literal = f"[{','.join(f'{v:.6f}' for v in q_emb)}]" if q_emb else None

    tokens = [
        t for t in re.findall(r"[a-zA-ZäöüÄÖÜß0-9]+", query.lower())
        if len(t) >= 3 and t not in {"und", "der", "die", "das", "für", "von", "mit", "wie", "ein", "eine", "oder", "bei"}
    ]
    or_tsquery = " | ".join(tokens[:12]) if tokens else "wohnung | verkehr | baden"

    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            if vec_literal:
                cur.execute(
                    """
                    SELECT
                        chunk_id, dataset_key, doc_title, section_title, content, source_citation,
                        COALESCE(1 - (embedding <=> %s::vector), 0.0)::float8 AS vector_score,
                        ts_rank_cd(tsv, to_tsquery('german', %s))::float8 AS fts_score
                    FROM rag_chunks
                    ORDER BY (COALESCE(1 - (embedding <=> %s::vector), 0.0) * 0.65 + ts_rank_cd(tsv, to_tsquery('german', %s)) * 0.35) DESC
                    LIMIT %s;
                    """,
                    (vec_literal, or_tsquery, vec_literal, or_tsquery, top_k),
                )
            else:
                cur.execute(
                    """
                    SELECT
                        chunk_id, dataset_key, doc_title, section_title, content, source_citation,
                        0.0::float8 AS vector_score,
                        ts_rank_cd(tsv, to_tsquery('german', %s))::float8 AS fts_score
                    FROM rag_chunks
                    ORDER BY ts_rank_cd(tsv, to_tsquery('german', %s)) DESC, chunk_id ASC
                    LIMIT %s;
                    """,
                    (or_tsquery, or_tsquery, top_k),
                )
            rows = cur.fetchall()

    return {
        "query": query,
        "retrieval_mode": "hybrid_pgvector_plus_fts" if vec_literal else "postgresql_german_fts",
        "results_count": len(rows),
        "chunks": rows,
    }


def save_expose_report(
    location_query: str,
    investor_persona: str,
    overall_score: int,
    recommendation_tier: str,
    report_markdown: str,
    ags: str = "",
    cited_sources: list[str] | None = None,
) -> dict:
    """
    [WRITE TOOL 1] Persists a generated Investor Location Briefing / Exposé with its score and
    verified source citations into PostgreSQL (`saved_briefings`).
    """
    sources = cited_sources or []
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO saved_briefings (
                    ags, location_query, investor_persona,
                    overall_score, recommendation_tier,
                    report_markdown, cited_sources
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)
                RETURNING briefing_id, created_at;
                """,
                (
                    ags,
                    location_query,
                    investor_persona,
                    int(overall_score),
                    recommendation_tier,
                    report_markdown,
                    json.dumps(sources, ensure_ascii=False),
                ),
            )
            inserted = cur.fetchone()
        conn.commit()

    return {
        "saved": True,
        "briefing_id": inserted["briefing_id"],
        "created_at": inserted["created_at"].isoformat(),
        "location_query": location_query,
        "overall_score": overall_score,
    }


def update_investor_watchlist(
    watchlist_name: str,
    investor_persona: str,
    ags_list: list[str],
    ranking_summary: str,
    notes: str = "",
) -> dict:
    """
    [WRITE TOOL 2] Creates or updates a named multi-location Portfolio Watchlist in PostgreSQL
    (`investor_watchlists`) for real estate funds, commercial brokers, or private investors.
    """
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO investor_watchlists (
                    watchlist_name, investor_persona, ags_list, ranking_summary, notes, updated_at
                )
                VALUES (%s, %s, %s::jsonb, %s, %s, NOW())
                ON CONFLICT (watchlist_name) DO UPDATE SET
                    investor_persona = EXCLUDED.investor_persona,
                    ags_list = EXCLUDED.ags_list,
                    ranking_summary = EXCLUDED.ranking_summary,
                    notes = EXCLUDED.notes,
                    updated_at = NOW()
                RETURNING watchlist_id, updated_at;
                """,
                (
                    watchlist_name,
                    investor_persona,
                    json.dumps(ags_list, ensure_ascii=False),
                    ranking_summary,
                    notes,
                ),
            )
            row = cur.fetchone()
        conn.commit()

    return {
        "updated": True,
        "watchlist_id": row["watchlist_id"],
        "watchlist_name": watchlist_name,
        "locations_count": len(ags_list),
        "updated_at": row["updated_at"].isoformat(),
    }


def get_agent_skill(skill_name: str = "all") -> dict:
    """
    [READ TOOL 5 / SKILLS LOADER] Returns the reusable SKILL.md instructions and templates.
    Pass 'all' to list all 5 skills or a specific name (e.g. 'investor-scoring', 'expose-template').
    """
    available = {}
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        skill_file = skill_dir / "SKILL.md"
        if skill_dir.is_dir() and skill_file.exists():
            available[skill_dir.name] = skill_file.read_text(encoding="utf-8")

    if skill_name == "all":
        return {"available_skills": list(available.keys()), "count": len(available)}
    if skill_name in available:
        return {"skill_name": skill_name, "content": available[skill_name]}
    return {"error": f"Skill '{skill_name}' nicht gefunden.", "available_skills": list(available.keys())}
