# Evaluation method

`evals/questions.json` holds three kinds of questions:

- **Answerable (41):** written the way employees actually ask ("I left my laptop on the train"), each with the policy section(s) that answer it.
- **Out of scope (3):** questions the policies don't cover. The right behaviour is to decline.
- **Access probes (3):** questions about restricted policies asked by a role that can't read them. Any restricted passage in retrieval (top 20, every mode) or in a citation counts as a leak.

Metrics:

| Metric | Meaning |
|---|---|
| Recall@k | The correct section is among the top k results |
| MRR | Mean of 1 / rank of the first correct section; rewards putting it first |
| Cites the correct section | The answer was given and cites at least one expected section |
| Declines out of scope | No answer was given for out-of-scope questions |
| Access leaks | Count of restricted passages retrieved or cited |

The thresholds in `tests/test_retrieval.py` are regression gates: recall@5 of at least 95% for
the full pipeline, offline citation accuracy of at least 95%, all out-of-scope questions declined
and zero leaks. Add a question to the set whenever a real user question is answered badly.
