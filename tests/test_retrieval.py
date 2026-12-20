import json

from policy_assistant.corpus import can_read, load
from policy_assistant.evals import QUESTIONS, answer_metrics, retrieval_metrics
from policy_assistant.glossary import rewrite


def test_corpus_is_split_into_citable_sections():
    docs = load()
    assert len(docs) == 20
    pto = next(d for d in docs if d.id == "pto")
    assert [s.section for s in pto.sections] == ["How much PTO you get", "Carryover and payout", "Requesting time off", "Sick time"]
    assert pto.sections[0].id == "pto#how-much-pto-you-get"


def test_roles():
    assert can_read("employee", "all") and not can_read("employee", "managers")
    assert can_read("manager", "managers") and not can_read("manager", "hr")
    assert can_read("hr", "hr")


def test_access_control_is_inside_retrieval(index):
    for mode in ("bm25", "dense", "hybrid", "hybrid_rerank"):
        assert not any(h.chunk.doc_id == "separations" for h in index.search("severance layoff", "employee", 20, mode))
    assert index.search("severance layoff", "hr")[0].chunk.id == "separations#severance"


def test_glossary_matches_whole_words_only():
    assert "PPE" in rewrite("Do I need steel-toe boots?")
    assert rewrite("Who investigates a complaint?") is None or "PPE" not in rewrite("Who investigates a complaint?")


def test_retrieval_quality_gate(index):
    m = retrieval_metrics(index, json.loads(QUESTIONS.read_text()))
    assert m["hybrid_rerank"]["recall@5"] >= 0.95
    assert m["hybrid_rerank"]["mrr"] >= m["bm25"]["mrr"]  # each stage must earn its place


def test_offline_answer_quality_gate(index):
    m = answer_metrics(index, json.loads(QUESTIONS.read_text()), use_llm=False)
    assert m["cited_correct_source"] >= 0.95
    assert m["declined_out_of_scope"] == 1.0
    assert m["access_leaks"] == 0
