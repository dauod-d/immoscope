# ImmoScope BW: Real estate location and expose planner on `daten.bw`

BIS5151: Generative Artificial Intelligence (WS 2026/27), Pforzheim University (Prof. Dr. Manuel Fritz, MBA).
Starting point: `daten.bw` and `MobiData BW` (Baden-Württemberg open administrative and mobility data).

ImmoScope BW generates source-backed location briefings, portfolio rankings, and client exposes for cities and addresses in Baden-Württemberg. It is built for real estate funds, commercial brokers, and private investors, combining official structural data in `SQL`, coordinate-based radius queries for rail and traffic, a `pgvector` RAG pipeline for state building and rent regulations (`LBO BW`, `Mietpreisbremse BW`, `Grundsteuer BW`), and five modular agent skills (`SKILL.md`).

## Quick start

Make sure Docker Desktop is running, then start the stack:

```bash
docker compose up -d --build
```

After 20 to 30 seconds, the containers, database tables, `daten.bw` datasets, RAG chunks, and n8n workflows are ready:

| Service | URL | Description |
| :--- | :--- | :--- |
| Investor demo cockpit (UI) | `http://localhost:8000` | Web frontend for single exposes, portfolio comparisons, and hard cases |
| n8n workflow automation | `http://localhost:5678` | Four pre-imported workflows (webhook intake, nightly CKAN sync, 30-case evaluator, MCP SSE agent) |
| Official MCP SSE endpoint | `http://localhost:8000/mcp/sse` | Model Context Protocol server with 6 read/write tools and a skills loader |
| Health and DB check | `http://localhost:8000/api/health` | Status of database tables, loaded skills, and LLM configuration |

## LLM configuration

The system runs after `docker compose up` even without an API key by falling back to deterministic, tool-grounded synthesis. When an LLM endpoint is reachable, it uses that model automatically. You can configure the provider in `.env` using `.env.example` as a template:

1. Local Ollama or Pforzheim University server (no token cost):
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://host.docker.internal:11434
   OLLAMA_MODEL=llama3.2
   OLLAMA_EMBED_MODEL=nomic-embed-text
   ```
2. Google Gemini API (optional, for cloud testing):
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

Run `docker compose up -d` to apply changes to `.env`.

## Core building blocks

1. n8n (`n8n/workflows/`, 4 workflows):
   - `WF1`: Active webhook workflow (`/webhook/immoscope-briefing`) for location exposes.
   - `WF2`: 24-hour scheduled workflow syncing metadata from the `daten.bw` and `MobiData BW` CKAN APIs.
   - `WF3`: Automated benchmark runner for all 30 pre-locked test cases.
   - `WF4`: Interactive chat agent using the official `MCP Client (SSE)` node (`http://mcp-server:8000/mcp/sse`).
2. MCP server (`mcp_server/`, 6 domain tools and a skills loader):
   - Read tools: `mcp_resolve_bw_location`, `mcp_get_demographics_and_housing`, `mcp_get_mobility_and_rail_score`, `mcp_retrieve_rag_sources`, `mcp_get_agent_skill`.
   - Write tools: `mcp_save_expose_report` (persists exposes in PostgreSQL) and `mcp_update_investor_watchlist` (maintains portfolio watchlists).
3. Skills (`skills/*/SKILL.md`, 5 procedures):
   - `investor-scoring`, `expose-template`, `source-citation`, `portfolio-comparison`, `risk-and-limitations-check`.
4. RAG (`data/rag_corpus/`, 3 knowledge datasets in PostgreSQL `pgvector` with German full-text search):
   - Dataset 1: Methodology, indicators, and licensing (`daten.bw`, StatLA BW, `dl-de/by-2-0`).
   - Dataset 2: Baden-Württemberg real estate regulations (`§ 37 LBO BW`, `Mietpreisbremse BW`, solar mandate `KlimaG BW`, property tax `LGrStG BW`).
   - Dataset 3: Regional residential and commercial real estate profiles for Baden-Württemberg.

## Running the evaluation

All 30 test cases were locked before implementation in `evaluation/test_cases.json` (see the root commit). Run the benchmark via CLI or n8n workflow 3:

```bash
curl -X POST http://localhost:8000/api/evaluate -H "Content-Type: application/json" -d "{\"only_core_10\": false, \"run_label\": \"readme-repro-check\"}"
```

Architecture details, business implications, costs, limitations, and GenAI stumbling blocks are documented in [PROJECT_DESCRIPTION.md](PROJECT_DESCRIPTION.md).
