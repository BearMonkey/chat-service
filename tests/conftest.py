import pytest
from services import history

@pytest.fixture(autouse=True)
def clear_conversations():
    history.conversations.clear()
    yield
    history.conversations.clear()