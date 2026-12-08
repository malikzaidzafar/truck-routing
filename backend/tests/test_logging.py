"""Provider keys travel in query strings, so request URLs must never reach the logs."""

import logging

import pytest
import respx

from services.infra.http import request_json


@respx.mock
def test_request_urls_with_keys_are_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    respx.get(url__startswith="https://api.tomtom.com/").respond(json={})
    with caplog.at_level(logging.INFO):
        request_json("tomtom", "GET", "https://api.tomtom.com/x", params={"key": "s3cret"})
    assert "s3cret" not in caplog.text
    assert "upstream tomtom GET 200" in caplog.text
