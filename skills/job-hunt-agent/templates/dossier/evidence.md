# Evidence bank

Every claim a CV may make. Each proof point carries **role tags**, a **date** (when the fact was measured or the work happened) and a **source**. A claim that is not here is not used. A number is copied exactly as written here. `scripts/tailor.py check` rejects any number in a generated CV or note that does not appear in this file or the master CV.

**Tags:** `BE` backend · `FE` frontend · `FS` full-stack · `AI` LLM apps, agents, RAG · `AIN` AI-native engineering (building through coding agents) · `PLAT` platform, infra · `MOB` mobile · `EVAL` evals, benchmarks · `PAY` payments · `DATA` databases, pipelines · `ML` model training · `HEALTH` health · `RT` real-time, voice · `DX` developer tools, open source

⏱ = goes stale; see `freshness.md` before using the number.

Source shorthand: **M** = master CV. **GH** = a GitHub repo. Add your own.

---

## How you work

| Proof point | Tags | Date | Source |
|---|---|---|---|
| Builds through coding agents (Claude Code, Codex); most time goes on judging whether model-written code is right | AIN, AI | 2025 | M |
| 1,200 merged pull requests across 40 repositories, March to November 2025 ⏱ | AIN | to 2025-11 | `gh search prs` |

## Example Payments: Software Engineer, Nov 2025 to present

| Proof point | Tags | Date | Source |
|---|---|---|---|
| Signed webhooks are the only thing that grants access; a key rotation never drops a payment | PAY, BE | 2025 | M |
| Classified 3,500 support conversations to rank where merchants get stuck, then wrote 28 help articles | AI, DATA, DX | 2025-11 | M |

## ExamPrep: founder and sole engineer (example.app)

One table per product. A product with several systems gets one row per system, so a CV can lead with the part the role hires for (the API for backend, the apps for mobile, the MCP server for agent tooling).

| Proof point | Tags | Date | Source |
|---|---|---|---|
| The API: 120 routes on Cloudflare Workers, D1 and R2; every write audited | BE, PLAT | 2025-12 | repo count |
| 410 users, 95 paying ⏱ | FS | 2025-11 | admin dashboard |

## Systems you designed and built

### Retrieval engine (Apr 2025 →, open source)

| Proof point | Tags | Date | Source |
|---|---|---|---|
| hit@5 0.925 against 0.375 for a vector baseline on FinanceBench, with bootstrap confidence intervals | AI, EVAL | 2025-10 | GH bench report |
| Traced a 50.5 s median query to its own tokenizer; the median fell to 1.9 s | BE, EVAL | 2025 | GH issue |

## Education, research, writing, awards

| Proof point | Tags | Date | Source |
|---|---|---|---|

## Unconfirmed (never used until confirmed)

Claims from older CVs or memory that you have not checked. An agent may ask you about them; it never writes them.

| Claim | Where it came from | Question to ask |
|---|---|---|

## Skills (only these may appear in a skills line)

- **Languages:** TypeScript, Python, Go, Rust, Java
- **Data:** Postgres, SQLite/D1, Redis, Kafka
- **Infra:** Cloudflare, GCP, AWS, Terraform
- **AI:** Claude Agent SDK, MCP, LangGraph, evals
