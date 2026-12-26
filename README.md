# Talent Dossier

Paste a deep-tech job description. Confirm the requirements. Get a dossier of **at most 10 people worth contacting**, found in papers and doctoral theses, with every claim backed by an extract you can reopen.

It is built for startups and recruiters who hire for roles where job boards fail: the right person wrote a thesis about it and is not looking.

## What you get

- **People, not a ranking.** No scores, no percentages. Each requirement is *demonstrated*, *partial* or *not found*.
- **Evidence for everything.** Each claim shows the extract, the link, the date of the source and the date it was read.
- **A sceptic inside.** One agent examines skills, another reconstructs the career, and a third challenges both. Open doubts stay visible in the dossier.
- **Honest gaps.** A source that failed is shown as failed, never as "not found". An unknown cost is shown as unknown, never as zero.
- **An empty dossier is possible.** The bar is not lowered to fill ten slots.

## Try it in two minutes, without any key

You need [uv](https://docs.astral.sh/uv/) and Node 22.

```bash
git clone https://github.com/EnricoBontempi/syntaxhack && cd syntaxhack
```

```bash
uv sync && (cd web && npm ci && npm run build)
```

```bash
SENZA_PASSWORD=1 uv run uvicorn --factory app.main:crea_app --port 8000
```

Open <http://localhost:8000>, click **Use a sample** and start a search. This mode uses 24 invented people and scripted answers: it shows how the product works, not real candidates.

## Run it on real sources

Copy `.env.example` to `.env`, then fill in `ANTHROPIC_API_KEY` and, optionally, a free `OPENALEX_API_KEY`. Set `LLM_MODO=vivo` and `FONTI_MODO=vivo`.

```bash
uv run --env-file .env python scripts/prova_pagata.py modelli
```

```bash
uv run --env-file .env uvicorn --factory app.main:crea_app --port 8000
```

A full search examines 10 people, or 20 if fewer than 5 pass. It is capped at $12 and the whole day at $36: a call that could exceed a cap does not start.

To put it online with a password, follow [docs/MESSA_ONLINE.md](docs/MESSA_ONLINE.md) (in Italian).

## How it works

```mermaid
flowchart LR
    JD[Job description] --> R[Requirements]
    R --> C{You confirm}
    C --> P[Papers agent]
    C --> T[Theses agent]
    P --> U[Profile matching<br/>rules, no model]
    T --> U
    U --> L[Reading and shortlist<br/>max 20 people]
    L --> K[Skills]
    L --> H[Career]
    K --> S[Sceptic]
    H --> S
    S -- objections and evidence requests, max 2 rounds --> K
    S --> D[Dossier<br/>max 10 people]
```

- **Sources:** [OpenAlex](https://openalex.org) for papers and theses, [HAL](https://hal.science) for French theses, [theses.fr](https://theses.fr) for theses in progress, [arXiv](https://arxiv.org) for full text.
- **Workflow:** LangGraph with checkpoints on SQLite. Kill the process and it resumes from the last finished step, without paying twice.
- **Models:** Claude Sonnet 5.6 judges, Claude Haiku 5.5 reads. Every answer must match a schema and every extract must exist in the source text, or it is rejected.
- **Matching a thesis to papers:** a shared ORCID or a thesis listing the paper makes a *certain* match. Two concordant clues, including institution or co-authors, make a *probable* one, always flagged. A name alone is never enough.
- **Interface:** React, served by the same FastAPI process.

The code is in Italian, like the product contract in [docs/CONTRACT.md](docs/CONTRACT.md).

## Results so far

Four real searches on public sources, 26 December 2026. No API key was available, so AI agents answered the model calls through a file queue (`LLM_MODO=coda`). Other AI agents, who had not built the tool, then judged each dossier as a hiring lead would.

| Role | Would contact | Maybe | No | Outcomes judged wrong | Time |
|---|---|---|---|---|---|
| Turbomachinery CFD | 3 | 6 | 1 | 4 of 50 | 29 min |
| Fusion edge plasma | 5 | 5 | 0 | 9 of 70 | 30 min |
| Hydrogen combustion | 7 | 2 | 1 | 4 of 46 | 18 min |
| Lattice Boltzmann on GPU | 4 | 3 | 3 | 4 of 49 | 18 min |
| **Total** | **19 of 40** | **16** | **5** | **21 of 215** | |

- **Below our own bar.** The target is 70% worth contacting; this is 48%. Only hydrogen combustion reaches it.
- All 540 extracts were found again in their source text, and the judges found no wrong person.
- **Not verified yet.** Two later changes, to thesis matching and shortlist order, have unit tests but no completed real search. The table describes the code before them.
- **Costs are estimates**, $0.54 to $0.78 per search, and too low: they leave out reasoning tokens. The paid API has never been called.
- No human expert has reviewed these people.

## Limits

- People who do not publish cannot be found. The product says so before you confirm.
- It reads abstracts first, and full text only when the paper is open on arXiv or, with a key, on OpenAlex.
- It says what a person has shown in public, not whether they want a new job.
- Common names are the hardest case. When in doubt, two profiles stay separate and the dossier says so.

## Privacy

Only public professional data is used. The system never infers age, health, origin, family or opinions, and rejects job requirements about them. Data is deleted after 90 days. Anyone can ask to be removed from the public `/rimozione` page. This repository contains no real candidate: tests and demo data use invented people.

## Reused from Lazarus

These pieces are adapted from [Lazarus](https://github.com/EnricoBontempi/lazarus) (MIT):

| Piece | Here |
|---|---|
| Language model calls and prices | `app/llm/` |
| Budget register | `app/budget/registro.py` |
| HTTP client, cache and recordings | `app/fonti/http.py` |
| Tool execution | `app/fonti/strumenti.py` |
| Merging parallel writes | `app/grafo/unioni.py`, `app/ids.py` |

Everything else was written for this project. Licences are in [LICENZE_TERZI.md](LICENZE_TERZI.md).

## Development

```bash
uv run ruff check . && uv run pytest -q -n auto && uv run python scripts/controlla_repo.py
```

```bash
cd web && npm run build && npm run prova
```

Current status and next steps: [docs/STATO.md](docs/STATO.md).
