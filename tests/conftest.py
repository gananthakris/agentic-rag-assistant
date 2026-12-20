import pytest

from policy_assistant.index import PolicyIndex


@pytest.fixture(scope="session")
def index():
    return PolicyIndex()
