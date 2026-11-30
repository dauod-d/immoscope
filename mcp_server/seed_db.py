"""
Seeds PostgreSQL + pgvector with:
1. daten.bw municipality metrics (merged by 8-digit AGS)
2. MobiData BW / NVBW mobility & rail nodes (geo-coordinates)
3. 3+ unstructured RAG knowledge datasets chunked by chapter + optional vector(768) embeddings
"""
from __future__ import annotations

import csv
import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

import psycopg

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAG_DIR = DATA_DIR / "rag_corpus"


def get_db_dsn() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://immoscope:immoscope_secret@db:5432/immoscope_bw",
    )


def wait_for_db(max_Attempts: int = 30) -> None:
    dsn = get_db_dsn()
    for attempt in range(1, max_Attempts + 1):
        try:
            with psycopg.connect(dsn, connect_timeout=3) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
                return
        except Exception as exc:
            print(f"[seed] Waiting for PostgreSQL ({attempt}/{max_Attempts}): {exc}")
            time.sleep(1.5)
    raise RuntimeError("PostgreSQL did not become ready in time.")


def compute_embedding_768(text: str) -> list[float] | None:
    """
    Computes a 768-d embedding via Ollama (nomic-embed-text) or Gemini API if configured.
    Returns None gracefully if neither embedding endpoint is reachable yet (hybrid FTS stays active).
    """
    provider = os.getenv("LLM_PROVIDER", "auto").lower()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434").rstrip("/")
    embed_model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    if provider in ("gemini", "auto") and gemini_key:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"text-embedding-004:embedContent?key={gemini_key}"
            )
            payload = {
                "model": "models/text-embedding-004",
                "content": {"parts": [{"text": text[:3500]}]},
            }
            req = Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                values = data.get("embedding", {}).get("values", [])
                if len(values) == 768:
                    return values
                if len(values) > 768:
                    return values[:768]
        except Exception:
            pass

    if provider in ("ollama", "auto"):
        try:
            req = Request(
                f"{ollama_base}/api/embeddings",
                data=json.dumps({"model": embed_model, "prompt": text[:3500]}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                vec = data.get("embedding", [])
                if len(vec) == 768:
                    return vec
        except Exception:
            pass

    return None


def parse_markdown_chunks(md_path: Path) -> list[dict]:
    raw = md_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    doc_title = md_path.stem
    for line in lines:
        if line.startswith("# "):
            doc_title = line[2:].strip()
            break

    sections = re.split(r"(?m)^##\s+", raw)
    chunks = []
    for part in sections[1:]:
        part_lines = part.strip().splitlines()
        if not part_lines:
            continue
        section_title = part_lines[0].strip()
        body = "\n".join(part_lines[1:]).strip()
        if not body:
            continue
        chunks.append(
            {
                "dataset_key": md_path.stem,
                "doc_title": doc_title,
                "section_title": section_title,
                "content": body,
                "source_citation": f"[RAG: {doc_title} | {section_title}]",
            }
        )
    return chunks


def seed_all() -> dict:
    wait_for_db()
    dsn = get_db_dsn()
    muni_count = 0
    mob_count = 0
    chunk_count = 0
    embedded_count = 0

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("ALTER TABLE saved_briefings ALTER COLUMN ags TYPE TEXT;")
            # 1. Seed municipalities
            with (DATA_DIR / "bw_municipalities.csv").open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cur.execute(
                        """
                        INSERT INTO municipalities (
                            ags, name, district, region, lat, lon,
                            population, pop_growth_5y_pct,
                            share_under_25_pct, share_25_64_pct, share_65_plus_pct,
                            avg_apartment_sqm, total_dwellings, living_space_per_capita_sqm,
                            rent_index_eur_sqm, bodenrichtwert_eur_sqm,
                            mietpreisbremse_active, data_year, source_dataset_id
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s
                        )
                        ON CONFLICT (ags) DO UPDATE SET
                            population = EXCLUDED.population,
                            pop_growth_5y_pct = EXCLUDED.pop_growth_5y_pct,
                            avg_apartment_sqm = EXCLUDED.avg_apartment_sqm,
                            rent_index_eur_sqm = EXCLUDED.rent_index_eur_sqm,
                            bodenrichtwert_eur_sqm = EXCLUDED.bodenrichtwert_eur_sqm,
                            mietpreisbremse_active = EXCLUDED.mietpreisbremse_active;
                        """,
                        (
                            row["ags"],
                            row["name"],
                            row["district"],
                            row["region"],
                            float(row["lat"]),
                            float(row["lon"]),
                            int(row["population"]),
                            float(row["pop_growth_5y_pct"]),
                            float(row["share_under_25_pct"]),
                            float(row["share_25_64_pct"]),
                            float(row["share_65_plus_pct"]),
                            float(row["avg_apartment_sqm"]),
                            int(row["total_dwellings"]),
                            float(row["living_space_per_capita_sqm"]),
                            float(row["rent_index_eur_sqm"]),
                            float(row["bodenrichtwert_eur_sqm"]),
                            row["mietpreisbremse_active"].lower() == "true",
                            int(row["data_year"]),
                            row["source_dataset_id"],
                        ),
                    )
                    muni_count += 1

            # 2. Seed mobility nodes
            with (DATA_DIR / "bw_mobility_nodes.csv").open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cur.execute(
                        """
                        INSERT INTO mobility_nodes (
                            node_id, station_name, ags, municipality_name,
                            node_category, rail_types, lat, lon,
                            daily_rail_departures, oepnv_gueteklasse,
                            ev_charging_points_1km, avg_daily_traffic_kfz,
                            barrier_free, source_dataset_id
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (node_id) DO UPDATE SET
                            daily_rail_departures = EXCLUDED.daily_rail_departures,
                            oepnv_gueteklasse = EXCLUDED.oepnv_gueteklasse,
                            ev_charging_points_1km = EXCLUDED.ev_charging_points_1km,
                            avg_daily_traffic_kfz = EXCLUDED.avg_daily_traffic_kfz;
                        """,
                        (
                            row["node_id"],
                            row["station_name"],
                            row["ags"],
                            row["municipality_name"],
                            row["node_category"],
                            row["rail_types"],
                            float(row["lat"]),
                            float(row["lon"]),
                            int(row["daily_rail_departures"]),
                            row["oepnv_gueteklasse"],
                            int(row["ev_charging_points_1km"]),
                            int(row["avg_daily_traffic_kfz"]),
                            row["barrier_free"].lower() == "true",
                            row["source_dataset_id"],
                        ),
                    )
                    mob_count += 1

            # 3. Seed RAG chunks (only re-seed if count differs)
            cur.execute("SELECT COUNT(*) FROM rag_chunks;")
            existing_chunks = cur.fetchone()[0]
            all_chunks = []
            for md_file in sorted(RAG_DIR.glob("*.md")):
                all_chunks.extend(parse_markdown_chunks(md_file))

            if existing_chunks != len(all_chunks):
                cur.execute("TRUNCATE TABLE rag_chunks RESTART IDENTITY;")
                for ch in all_chunks:
                    emb = compute_embedding_768(f"{ch['doc_title']} - {ch['section_title']}\n{ch['content']}")
                    vec_literal = f"[{','.join(f'{v:.6f}' for v in emb)}]" if emb else None
                    if emb:
                        embedded_count += 1
                    cur.execute(
                        """
                        INSERT INTO rag_chunks (
                            dataset_key, doc_title, section_title,
                            content, source_citation, embedding
                        ) VALUES (%s, %s, %s, %s, %s, %s::vector);
                        """,
                        (
                            ch["dataset_key"],
                            ch["doc_title"],
                            ch["section_title"],
                            ch["content"],
                            ch["source_citation"],
                            vec_literal,
                        ),
                    )
                chunk_count = len(all_chunks)
            else:
                chunk_count = existing_chunks

        conn.commit()

    summary = {
        "municipalities_seeded": muni_count,
        "mobility_nodes_seeded": mob_count,
        "rag_chunks_ready": chunk_count,
        "vector_embeddings_computed": embedded_count,
    }
    print(f"[seed] Database ready: {json.dumps(summary)}")
    return summary


if __name__ == "__main__":
    seed_all()
