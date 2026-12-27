import os

import pytest


@pytest.fixture
def base():
    return os.environ.get("BASE", "http://127.0.0.1:8765")
