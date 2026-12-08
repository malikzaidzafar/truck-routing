import httpx
import pytest
import respx

from services.infra.errors import RateLimited, UpstreamError, UpstreamStatus, UpstreamTimeout
from services.infra.http import client, request_json

URL = "https://provider.example/api"


def call(**kwargs: object) -> object:
    return request_json("example", "GET", URL, sleep=lambda _s: None, **kwargs)  # type: ignore[arg-type]


@respx.mock
def test_returns_parsed_json() -> None:
    respx.get(URL).respond(json={"ok": True})
    assert call() == {"ok": True}


@respx.mock
def test_server_errors_are_retried_then_succeed() -> None:
    respx.get(URL).mock(side_effect=[httpx.Response(503), httpx.Response(200, json=[1])])
    assert call() == [1]


@respx.mock
def test_server_errors_exhaust_retries() -> None:
    route = respx.get(URL).respond(502)
    with pytest.raises(UpstreamError, match="answered 502"):
        call()
    assert route.call_count == 3


@respx.mock
def test_timeouts_become_upstream_timeout() -> None:
    respx.get(URL).mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(UpstreamTimeout):
        call()


@respx.mock
def test_connection_failures_become_upstream_error() -> None:
    respx.get(URL).mock(side_effect=httpx.ConnectError("down"))
    with pytest.raises(UpstreamError, match="unreachable"):
        call()


@respx.mock
@pytest.mark.parametrize(("header", "seconds"), [("39236", 39236), ("2.5", 2), (None, 60)])
def test_rate_limit_carries_retry_after(header: str | None, seconds: int) -> None:
    respx.get(URL).respond(429, headers={"Retry-After": header} if header else {})
    with pytest.raises(RateLimited) as caught:
        call()
    assert caught.value.retry_after_s == seconds


@respx.mock
def test_client_errors_are_not_retried_and_keep_the_body() -> None:
    route = respx.get(URL).respond(400, json={"detailedError": {"code": "NO_ROUTE_FOUND"}})
    with pytest.raises(UpstreamStatus) as caught:
        call()
    assert route.call_count == 1
    assert caught.value.status == 400
    assert caught.value.body == {"detailedError": {"code": "NO_ROUTE_FOUND"}}


@respx.mock
def test_non_json_error_body_is_kept_as_text() -> None:
    respx.get(URL).respond(404, text="not here")
    with pytest.raises(UpstreamStatus) as caught:
        call()
    assert caught.value.body == "not here"


def test_one_shared_client() -> None:
    assert client() is client()
