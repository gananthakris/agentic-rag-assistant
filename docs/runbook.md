# Runbook

| | |
|---|---|
| Health | `GET /healthz` |
| API docs | `/api/docs` |
| Memory | about 430 MB with both models loaded (fits a 512 MB instance) |

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | unset | Turns on the Claude agent. Unset means offline answers. |
| `ASSISTANT_MODE` | `auto` | `auto`, `llm` or `offline` |
| `ASSISTANT_MODEL` | `claude-opus-5-5` | Model for the agent |
| `LLM_DAILY_LIMIT` | `200` | Questions per day answered by Claude; beyond it, offline |
| `QUESTIONS_PER_HOUR` | `60` | Per-IP rate limit |
| `GRADE_STRONG` / `GRADE_RELEVANT` | `-6` / `-9` | Reranker thresholds for strong and relevant matches |
| `CORPUS_DIR` | `corpus/` | Where policy markdown lives |

## Adding or changing a policy
1. Add or edit a markdown file in `corpus/` with `title`, `owner`, `audience` (`all`, `managers` or `hr`) and `updated`.
2. Add at least one question for it to `evals/questions.json`.
3. Run `uv run policy-assistant eval` and `uv run pytest`. If a quality gate fails, fix retrieval before shipping.
4. Redeploy; the index is rebuilt at startup.

## Troubleshooting
| Symptom | Likely cause | Action |
|---|---|---|
| Correct answers declined | Grade threshold too strict for new content | Check scores in the answer trace; re-run eval before changing `GRADE_STRONG` |
| Wrong section cited | Vocabulary gap | Add the everyday phrasing to `glossary.py` and a question to the eval set |
| Slow first request | Models loading | Normal on cold start; the Docker image already contains the models |
