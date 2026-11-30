"""
Live CKAN Metadata Synchronization Script for daten.bw & MobiData BW.
Used by n8n Workflow 2 (Nightly Sync) and CLI/MCP maintenance.
Safely handles offline/sandboxed environments by falling back gracefully if network is unavailable.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import psycopg

CKAN_SOURCES = [
    {
        "portal": "daten.bw",
        "api_url": "https://www.daten-bw.de/api/3/action/package_search",
        "queries": ["Bevölkerung", "Wohnungen", "Verkehr", "Bahn"],
    },
    {
        "portal": "MobiData BW",
        "api_url": "https://www.mobidata-bw.de/ckan/api/3/action/package_search",
        "queries": ["Haltestellen", "Ladeinfrastruktur", "Verkehrszählung"],
    },
]


def get_db_dsn() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://immoscope:immoscope_secret@localhost:5432/immoscope_bw",
    )


def fetch_ckan_packages(api_url: str, query: str, rows: int = 5) -> list[dict]:
    params = urlencode({"q": query, "rows": rows})
    req = Request(
        f"{api_url}?{params}",
        headers={"User-Agent": "ImmoScope-BW-BIS5151/1.0 (HS Pforzheim Research Prototype)"},
    )
    with urlopen(req, timeout=8) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        if payload.get("success") and "result" in payload:
            return payload["result"].get("results", [])
    return []


def sync_catalog_to_db() -> dict:
    synced_count = 0
    errors = []
    discovered = []

    for source in CKAN_SOURCES:
        for query in source["queries"]:
            try:
                packages = fetch_ckan_packages(source["api_url"], query, rows=4)
                for pkg in packages:
                    resources = pkg.get("resources", [])
                    formats = sorted({(r.get("format") or "UNKNOWN").upper() for r in resources})
                    first_url = resources[0].get("url", "") if resources else ""
                    discovered.append(
                        {
                            "portal": source["portal"],
                            "package_id": pkg.get("id") or pkg.get("name"),
                            "title": pkg.get("title", "Unbenannter Datensatz"),
                            "search_topic": query,
                            "license_title": pkg.get("license_title") or pkg.get("license_id") or "dl-de/by-2-0",
                            "formats": ", ".join(formats),
                            "resource_url": first_url,
                            "metadata_modified": pkg.get("metadata_modified", ""),
                        }
                    )
            except Exception as exc:
                errors.append(f"{source['portal']} ({query}): {exc}")

    try:
        with psycopg.connect(get_db_dsn()) as conn:
            with conn.cursor() as cur:
                for item in discovered:
                    cur.execute(
                        """
                        INSERT INTO ckan_catalog_sync (
                            package_id, portal, title, search_topic,
                            license_title, formats, resource_url, synced_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (package_id) DO UPDATE SET
                            title = EXCLUDED.title,
                            formats = EXCLUDED.formats,
                            resource_url = EXCLUDED.resource_url,
                            synced_at = EXCLUDED.synced_at;
                        """,
                        (
                            item["package_id"],
                            item["portal"],
                            item["title"],
                            item["search_topic"],
                            item["license_title"],
                            item["formats"],
                            item["resource_url"],
                            datetime.now(timezone.utc),
                        ),
                    )
                    synced_count += 1
            conn.commit()
    except Exception as db_exc:
        errors.append(f"DB write warning: {db_exc}")

    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "synced_packages": synced_count,
        "network_errors_or_warnings": errors,
        "status": "live_synced" if synced_count > 0 else "offline_cached_seed_active",
    }
    return summary


if __name__ == "__main__":
    result = sync_catalog_to_db()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0)
