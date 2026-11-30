"""
ImmoScope BW Server:
- Exposes Model Context Protocol (MCP) Server via SSE (`/sse`, `/messages/`) with 6+ Read/Write tools
- Exposes REST API (`/api/...`) for n8n workflows, evaluation runner, and CKAN sync
- Serves the Investor Demo Cockpit UI (`/`)
"""
from __future__ import annotations

import json
import os
from urllib.request import Request, urlopen

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from mcp_server.agent_runner import generate_investor_briefing, run_systematic_evaluation
from mcp_server.core_tools import (
    get_agent_skill,
    get_demographics_and_housing,
    get_mobility_and_rail_score,
    resolve_bw_location,
    retrieve_rag_sources,
    save_expose_report,
    update_investor_watchlist,
)
from mcp_server.seed_db import get_db_dsn
from mcp_server.ui_template import INDEX_HTML
from scripts.sync_daten_bw import sync_catalog_to_db

# 1. Define Official MCP Server with 6 Domain Read/Write Tools + Skills Loader
mcp = FastMCP("ImmoScope-BW-MCP")


@mcp.tool()
def mcp_resolve_bw_location(query: str) -> str:
    """[READ] Löst Stadt, PLZ oder Straße in Baden-Württemberg in 8-stelligen AGS und Koordinaten auf und erkennt Orte außerhalb von BW."""
    return json.dumps(resolve_bw_location(query), ensure_ascii=False)


@mcp.tool()
def mcp_get_demographics_and_housing(ags: str, persona: str = "Privatanleger") -> str:
    """[READ] Liest Bevölkerung, Alterskohorten, Wohnungsbestand, Ø Wohnungsgröße (m²), Richtmiete und Mietpreisbremse aus daten.bw per AGS."""
    return json.dumps(get_demographics_and_housing(ags, persona), ensure_ascii=False)


@mcp.tool()
def mcp_get_mobility_and_rail_score(
    ags: str,
    lat: float | None = None,
    lon: float | None = None,
    radius_km: float = 5.0,
) -> str:
    """[READ] Analysiert Bahnhöfe, tägliche Schienenabfahrten, NVBW-ÖPNV-Güteklasse, E-Ladesäulen und Straßenverkehr (MobiData BW) im Radius."""
    return json.dumps(get_mobility_and_rail_score(ags, lat, lon, radius_km), ensure_ascii=False)


@mcp.tool()
def mcp_retrieve_rag_sources(query: str, top_k: int = 4) -> str:
    """[READ] Durchsucht die 3+ RAG-Wissensdatensätze (LBO BW, Mietpreisbremse, Grundsteuer, Open-Data-Methodik, Marktprofile) mit Zitaten."""
    return json.dumps(retrieve_rag_sources(query, top_k), ensure_ascii=False, default=str)


@mcp.tool()
def mcp_save_expose_report(
    location_query: str,
    investor_persona: str,
    overall_score: int,
    recommendation_tier: str,
    report_markdown: str,
    ags: str = "",
) -> str:
    """[WRITE] Speichert ein generiertes Standort-Briefing / Exposé revisionssicher in der PostgreSQL-Datenbank."""
    return json.dumps(
        save_expose_report(
            location_query=location_query,
            investor_persona=investor_persona,
            overall_score=overall_score,
            recommendation_tier=recommendation_tier,
            report_markdown=report_markdown,
            ags=ags,
        ),
        ensure_ascii=False,
    )


@mcp.tool()
def mcp_update_investor_watchlist(
    watchlist_name: str,
    investor_persona: str,
    ags_csv: str,
    ranking_summary: str,
    notes: str = "",
) -> str:
    """[WRITE] Erstellt oder aktualisiert eine Portfolio-Watchlist mehrerer BW-Gemeinden (AGS kommagetrennt) in der Datenbank."""
    ags_list = [x.strip() for x in ags_csv.split(",") if x.strip()]
    return json.dumps(
        update_investor_watchlist(watchlist_name, investor_persona, ags_list, ranking_summary, notes),
        ensure_ascii=False,
    )


@mcp.tool()
def mcp_get_agent_skill(skill_name: str = "all") -> str:
    """[SKILL] Lädt eine der 5 wiederverwendbaren SKILL.md-Prozeduren (z. B. 'investor-scoring', 'expose-template', 'source-citation')."""
    return json.dumps(get_agent_skill(skill_name), ensure_ascii=False)


# 2. FastAPI Application + Mounted MCP SSE Transport
app = FastAPI(
    title="ImmoScope BW – MCP, Skills & RAG Server",
    version="1.0.0",
)


class BriefingRequest(BaseModel):
    query: str
    persona: str = "Immobilienfonds"
    via_n8n: bool = False


class EvalRequest(BaseModel):
    only_core_10: bool = False
    run_label: str = "n8n-eval-run"


@app.get("/", response_class=HTMLResponse)
def serve_cockpit() -> str:
    return INDEX_HTML


@app.get("/api/health")
def health_check() -> dict:
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c FROM municipalities;")
            muni_c = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) AS c FROM mobility_nodes;")
            mob_c = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) AS c FROM rag_chunks;")
            rag_c = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) AS c FROM saved_briefings;")
            brief_c = cur.fetchone()["c"]
    return {
        "status": "ok",
        "mcp_tools_registered": 7,
        "skills_loaded": get_agent_skill("all")["available_skills"],
        "database_counts": {
            "municipalities": muni_c,
            "mobility_nodes": mob_c,
            "rag_chunks": rag_c,
            "saved_briefings": brief_c,
        },
        "llm_provider_env": os.getenv("LLM_PROVIDER", "auto"),
    }


@app.post("/api/briefing")
def api_create_briefing(req: BriefingRequest) -> dict:
    if req.via_n8n:
        n8n_webhook = os.getenv("N8N_BRIEFING_WEBHOOK_URL", "http://n8n:5678/webhook/immoscope-briefing")
        try:
            http_req = Request(
                n8n_webhook,
                data=json.dumps({"query": req.query, "persona": req.persona}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(http_req, timeout=50) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                if isinstance(payload, dict) and payload.get("report_markdown"):
                    payload["routed_via"] = "n8n_workflow_1"
                    return payload
        except Exception as exc:
            print(f"[ui->n8n] Webhook not active yet, executing direct MCP pipeline: {exc}")

    result = generate_investor_briefing(query=req.query, persona=req.persona, persist_to_db=True)
    result["routed_via"] = "mcp_agent_direct"
    return result


@app.post("/api/sync-ckan")
def api_sync_ckan() -> dict:
    return sync_catalog_to_db()


@app.post("/api/evaluate")
def api_evaluate(req: EvalRequest) -> dict:
    return run_systematic_evaluation(only_core_10=req.only_core_10, run_label=req.run_label)


@app.get("/api/saved-briefings")
def api_list_briefings() -> dict:
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT briefing_id, ags, location_query, investor_persona,
                       overall_score, recommendation_tier, cited_sources, created_at
                FROM saved_briefings
                ORDER BY briefing_id DESC
                LIMIT 25;
                """
            )
            rows = cur.fetchall()
    return {"count": len(rows), "items": rows}


@app.get("/api/watchlists")
def api_list_watchlists() -> dict:
    with psycopg.connect(get_db_dsn(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM investor_watchlists ORDER BY updated_at DESC LIMIT 25;")
            rows = cur.fetchall()
    return {"count": len(rows), "items": rows}


# Expose REST wrappers of individual MCP tools for inspection & n8n HTTP Tool calls
@app.get("/api/tools/resolve")
def api_tool_resolve(query: str) -> dict:
    return resolve_bw_location(query)


@app.get("/api/tools/demographics")
def api_tool_demographics(ags: str, persona: str = "Privatanleger") -> dict:
    return get_demographics_and_housing(ags, persona)


@app.get("/api/tools/mobility")
def api_tool_mobility(ags: str, lat: float | None = None, lon: float | None = None) -> dict:
    return get_mobility_and_rail_score(ags, lat, lon)


@app.get("/api/tools/rag")
def api_tool_rag(query: str, top_k: int = 4) -> dict:
    return retrieve_rag_sources(query, top_k)


import inspect

# Mount official MCP SSE server at /mcp (SSE endpoint: http://mcp-server:8000/mcp/sse)
_sse_sig = inspect.signature(mcp.sse_app)
if "mount_path" in _sse_sig.parameters:
    app.mount("/mcp", mcp.sse_app(mount_path="/mcp"))
else:
    app.mount("/mcp", mcp.sse_app())
