# Solution design

**Client:** Halvorsen Logistics (fictional), 400 employees across offices, warehouses and fleet.

## Problem
Employees ask HR, IT and Finance the same questions every week because the answers are buried
in 20 policy documents. A plain chatbot is worse than nothing if it answers confidently from
the wrong policy, or leaks HR-only material to the warehouse floor.

## Requirements
| Requirement | How it is met |
|---|---|
| Answers must be traceable | Every claim carries a citation to a policy section; citations are verified against what was retrieved |
| Only show what the asker may read | Role filter inside BM25 and Qdrant; role bound server-side |
| Say "I don't know" | Retrieval grade gates answering; declines name the owning team |
| Measurable quality | 47-question eval set; tests gate recall, citation accuracy, refusals and leaks |
| Works without an AI budget | Offline engine quotes the best sentences; Claude is optional |

## Retrieval design
- **Chunking:** one chunk per policy section (`##` heading), so a citation points to something a person can read and check. Title and section name are indexed with the text.
- **Hybrid search:** BM25 catches exact terms (FMLA, 401(k), $250); BGE-small embeddings catch paraphrase ("left my laptop" to "lost device"). Results are fused with reciprocal rank fusion (k=60).
- **Reranking:** a MiniLM cross-encoder rescores the top 20. On the eval set it lifts "right section first" from 81% to 83% and MRR from 0.86 to 0.89.
- **Grading:** the reranker score decides strong / weak / none. Thresholds were set from the score distributions on the eval set, not guessed.

## Agent design
Claude gets two strict tools: `search_policies(query)` and `submit_answer(found, answer, citations)`.
Each search returns a relevance grade; the system prompt tells the model to rewrite and search again
when the grade is weak (at most 3 searches). The model never sees the role and cannot widen it.
On API errors, refusals or an answer with no verifiable citation, the request falls back to the
offline engine instead of failing.

## Production path
| Here | Production |
|---|---|
| Markdown corpus in the repo | Sync from SharePoint / Confluence / Google Drive with change detection |
| In-memory Qdrant | Qdrant Cloud or pgvector, rebuilt on document change |
| Demo personas | SSO groups mapped to audiences |
| Local eval run | Nightly eval in CI plus sampled human review of live answers |
