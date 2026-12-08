from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _frozen(frozen_and_clean: None) -> Iterator[None]:
    yield
