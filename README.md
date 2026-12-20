# PolicyPilot: agentic RAG that answers policy questions with sources

An assistant that answers employees' questions from company policies. It searches with
hybrid retrieval, grades its own results, rewrites the query when the match is weak, and
cites the exact passage behind every claim. It only searches what the asker is allowed to
read. Built as a production-style reference implementation; **Halvorsen Logistics and its
policies are fictional.**

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/gananthakris/agentic-rag-assistant)

![A question answered with a citation, and the search, grade and rewrite steps behind it](docs/media/ask.png)

**Stack:** Python 3.12 · Claude (tool use) · Qdrant · FastEmbed (BGE embeddings, MiniLM cross-encoder) · BM25 · FastAPI · React + TypeScript · Docker · Render

## Results

Measured on 42 everyday questions with a known correct policy section, 3 the policies don't
answer and 3 that probe access control (`policy-assistant eval`, also shown in the app).

| Retrieval | Right section first | In top 5 | MRR |
|---|---|---|---|
| Keyword (BM25) | 69% | 86% | 0.76 |
| Vector | 74% | 98% | 0.83 |
| Hybrid (BM25 + vector, RRF) | 79% | 95% | 0.85 |
| **Hybrid + reranker** | **81%** | **98%** | **0.88** |

| Answers (offline engine) | |
|---|---|
| Cites the correct section | 100% |
| Declines questions the policies don't cover | 100% |
| Restricted passages leaked | 0 |
| Median answer time | ~70 ms |

The tests fail if these drop below their gates, so a change that hurts quality can't ship quietly.

## How it works

```mermaid
flowchart LR
    Q([Question + who is asking]) --> S[Hybrid search<br/>BM25 + vectors in Qdrant<br/>filtered by access level]
    S --> F[Reciprocal rank fusion] --> R[Cross-encoder rerank]
    R --> G{Grade the best match}
    G -- weak --> W[Rewrite the query<br/>in policy vocabulary] --> S
    G -- strong --> A[Answer with citations]
    G -- nothing relevant --> N([Say so, and who owns<br/>the closest policy])
    A --> V{Every citation was<br/>actually retrieved?}
    V -- yes --> OK([Answer + sources])
    V -- no --> D[Drop it; no valid<br/>citation means fall back]
```

- **Access control lives in retrieval.** The asker's role becomes a Qdrant payload filter and a BM25 filter, so restricted text is never retrieved, never shown to the model and never cited. The model cannot change the role: it is bound server-side.
- **Self-grading retrieval.** A cross-encoder scores the best passage. Weak results trigger a rewrite and a second search. The agent sees the grade on every search; the offline engine uses a vocabulary map ("vacation" to "paid time off").
- **Citations are verified, not trusted.** The agent must cite passage ids. Any id it did not retrieve in this conversation is dropped; an answer with no valid citation falls back to the quoted answer.
- **Two engines, one contract.** With an API key, Claude (`claude-opus-5-5`, server-side fallback on refusals) searches as a tool and writes the answer. Without one, the same pipeline answers by quoting the two best sentences. Either way you get an answer, sources and a trace.
- **Honest "I don't know".** Questions the policies don't answer get a plain decline and the owning team to ask.

| Ask | Access control | Quality |
|---|---|---|
| ![Ask](docs/media/ask.png) | ![Employee asks about severance and is told it isn't available; HR gets the answer](docs/media/access-hr.png) | ![Quality](docs/media/quality.png) |

## Run it

```bash
docker compose up --build        # http://localhost:8000
```

Or for development:

```bash
uv sync
npm --prefix frontend ci && npm --prefix frontend run build
uv run policy-assistant serve    # http://127.0.0.1:8000
uv run policy-assistant ask "Can I work from Portugal for two weeks?" --role employee
uv run policy-assistant eval     # rewrites evals/report.json
uv run pytest                    # 19 tests, including the quality gates
```

No API key is needed: retrieval, grading and reranking run locally on small ONNX models.
Set `ANTHROPIC_API_KEY` (or `ant auth login`) to have Claude write the answers, and run
`policy-assistant eval --llm` to measure the agent too.

Docs: [Solution design](docs/solution-design.md) · [Runbook](docs/runbook.md) · [Evaluation method](docs/evaluation.md)

## Repository layout

```
corpus/                 20 policy documents (markdown with owner, audience, updated date)
evals/questions.json    42 answerable, 3 out-of-scope and 3 access-control questions
src/policy_assistant/
  corpus.py             parsing, section chunks, roles
  index.py              BM25, Qdrant vectors, RRF fusion, cross-encoder rerank, access filter
  glossary.py           offline query rewriting
  agent.py              Claude agent loop, offline engine, grading, citation guard
  evals.py              retrieval and answer metrics
  api.py                REST API and web app
frontend/               React app: Ask, Policies, Quality
```
