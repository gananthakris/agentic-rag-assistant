import json
from types import SimpleNamespace

import pytest

from policy_assistant import agent as agent_mod
from policy_assistant.agent import answer, answer_offline


def tool_use(id_, name, input_):
    return SimpleNamespace(type="tool_use", id=id_, name=name, input=input_)


def reply(*blocks, stop="tool_use"):
    return SimpleNamespace(stop_reason=stop, content=list(blocks))


class FakeClaude:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


@pytest.fixture
def claude(monkeypatch):
    def install(responses):
        fake = FakeClaude(responses)
        monkeypatch.setattr(agent_mod, "client", lambda: fake)
        return fake

    return install


def submit(found, text, citations):
    return tool_use("s", "submit_answer", {"found": found, "answer": text, "citations": citations})


def test_offline_answer_cites_the_policy(index):
    a = answer_offline("What's the 401k match?", "employee", index)
    assert a.found and a.citations[0].chunk_id == "benefits#401-k"
    assert "100% of the first 4%" in a.text and "[1]" in a.text


def test_offline_declines_out_of_scope(index):
    a = answer_offline("What is Halvorsen's stock price?", "employee", index)
    assert not a.found and not a.citations


def test_agent_rewrites_a_weak_search_then_answers(index, claude):
    fake = claude([
        reply(tool_use("t1", "search_policies", {"query": "bring dog to work"})),
        reply(tool_use("t2", "search_policies", {"query": "paid time off accrual days per year"})),
        reply(submit(True, "You get 20 days of PTO a year [1].", ["pto#how-much-pto-you-get"])),
    ])
    a = answer("How many vacation days do I get?", "employee", index, use_llm=True)
    assert a.engine == "agent" and a.found
    assert [c.chunk_id for c in a.citations] == ["pto#how-much-pto-you-get"]
    actions = [s.action for s in a.trace]
    assert actions.count("search") == 2 and "rewrite" in actions
    first_result = json.loads(fake.requests[1]["messages"][-1]["content"][0]["content"])
    assert first_result["grade"] in ("weak", "none")


def test_citations_the_agent_never_retrieved_are_dropped(index, claude):
    claude([
        reply(tool_use("t1", "search_policies", {"query": "401k match"})),
        reply(submit(True, "Match is 4% [1], severance is 2 weeks [2].", ["benefits#401-k", "separations#severance"])),
    ])
    a = answer("401k?", "employee", index, use_llm=True)
    assert [c.chunk_id for c in a.citations] == ["benefits#401-k"]
    assert any(s.action == "guard" for s in a.trace)


def test_role_is_bound_server_side(index, claude):
    fake = claude([
        reply(tool_use("t1", "search_policies", {"query": "severance pay layoff"})),
        reply(submit(False, "I couldn't find that.", [])),
    ])
    answer("severance?", "employee", index, use_llm=True)
    result = json.loads(fake.requests[1]["messages"][-1]["content"][0]["content"])
    assert not any(r["id"].startswith("separations#") for r in result["results"])


def test_uncited_answer_falls_back_to_offline(index, claude):
    claude([reply(submit(True, "Probably 20 days.", []))])
    a = answer("How many vacation days do I get in my first year?", "employee", index, use_llm=True)
    assert a.engine == "offline" and a.citations


def test_refusal_falls_back_to_offline(index, claude):
    claude([reply(stop="refusal")])
    a = answer("What's the 401k match?", "employee", index, use_llm=True)
    assert a.engine == "offline" and a.found


def test_search_limit(index, claude):
    fake = claude([
        reply(tool_use("a", "search_policies", {"query": "x one"}), tool_use("b", "search_policies", {"query": "x two"}),
              tool_use("c", "search_policies", {"query": "x three"}), tool_use("d", "search_policies", {"query": "x four"})),
        reply(submit(False, "Not found.", [])),
    ])
    answer("x", "employee", index, use_llm=True)
    results = fake.requests[1]["messages"][-1]["content"]
    assert len(results) == 4 and "limit" in results[3]["content"]
