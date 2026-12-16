# Role playbooks

One playbook per role family you apply to. Each sets the title line, the angle, the order projects lead in, the tags to pull from `evidence.md`, the skills order, what to cut, and the honest limits. The **lead project** is the one that answers the posting most directly; a specific match found in company research can move a project to the top. See `references/niche.md` in the skill for how to choose families.

## <Product> by role

When one product is several systems, say which part leads for which family. Generic product descriptions make generic CVs.

| Role family | Parts to lead with |
|---|---|
| Backend | The API, webhooks deduplicated, guarded status writes, migrations and the restore drill |
| Mobile | The Expo apps, offline packs, the answer outbox |
| AI-native, agent tooling | The MCP server |
| AI engineer | The tutor and its eval set |

## Always on

Blocks that go on every CV of a kind (mirror them in `config.json` → `pins`): e.g. the code forge on every backend, platform and founding CV. Cut only when the page forces it, and say why in `RISKS`.

---

## Backend engineer
- **Title line:** Backend Engineer · *production backends, payments and data integrity*
- **Angle:** owns systems where a wrong write costs money or trust; designs the data layer first.
- **Lead order:** current job (payments) → product API and reliability → code forge → commerce backend → retrieval engine.
- **Pull tags:** BE, PAY, DATA, then PLAT.
- **Skills order:** the languages the posting names first, then data, then infra.
- **Cut:** research detail, writing.
- **Limits:** no PHP or Ruby; if the posting's main language is missing, lead with what you shipped nearest to it and put the gap in `RISKS`.

## AI engineer (LLM apps, agents, RAG, voice)
- **Title line:** AI Engineer · *agents and retrieval that are measured before they ship*
- **Angle:** the model never decides what is true; deterministic code around it and evaluations before claims.
- **Lead order:** retrieval engine → product tutor with its eval set → AI contract → MCP server.
- **Pull tags:** AI, EVAL, RT, then BE.
- **Cut:** payments detail (one line), forge internals.

## AI-native engineer (builds through coding agents; AI-first teams)
- **Title line:** AI-Native Engineer · *shipping through coding agents, and proving their code right*
- **Angle:** directs coding agents across many repositories and built the system that keeps their output correct: review procedures, hooks, verification first.
- **Lead order:** the engineering system → product as what it produced → speed with tests (forge: lines and tests in days) → MCP server.
- **Limits:** every speed number travels with its test count; volume alone reads as noise.

## Founding engineer, early-stage
- **Title line:** Founding Engineer · *zero to production, alone, with paying users*
- **Lead order:** product (users, dated) → forge and other fast builds with tests → current job.
- **Angle:** has done every role on a small team.

## Wider families

Families you take when the net goes wide (solutions engineer, research engineer, technical writer, data engineer, expert networks that pay for coding or domain expertise, part-time and fractional contracts). For each: the nearest playbook above, the title line, the lead order, the limits.

## Never

Families you skip and why (equity-only roles, a sector that conflicts with your employer, people-manager roles).
