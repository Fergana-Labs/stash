"""Provider and credential boundaries for existing X URL clips."""

from types import SimpleNamespace

import httpx
import pytest

from backend.config import settings
from backend.services import tweet_fetch


@pytest.fixture
def requests(monkeypatch):
    calls = []

    def handle(request):
        calls.append(request)
        if request.url.path == "/twitter/tweets":
            tweet = {
                "id": "500",
                "text": "first",
                "replyCount": 1,
                "author": {"userName": "alice"},
            }
            return httpx.Response(200, json={"tweets": [tweet]})
        if "cursor" not in request.url.params:
            return httpx.Response(
                200, json={"tweets": [], "has_next_page": True, "next_cursor": "p2"}
            )
        reply = {
            "id": "501",
            "text": "second",
            "inReplyToId": "500",
            "author": {"userName": "alice"},
        }
        return httpx.Response(200, json={"tweets": [reply]})

    def client(**kwargs):
        return httpx.AsyncClient(transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr(tweet_fetch, "httpx", SimpleNamespace(AsyncClient=client))
    monkeypatch.setattr(settings, "TWITTERAPI_IO_KEY", "old-key")
    monkeypatch.setattr(settings, "BLIPBIRD_API_KEY", "new-key")
    return calls


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("provider", "host", "key"),
    [
        ("twitterapi.io", "api.twitterapi.io", "old-key"),
        ("blipbird", "api.blipbird.com", "new-key"),
    ],
)
async def test_clip_keeps_author_thread_on_selected_host(
    monkeypatch, requests, provider, host, key
):
    monkeypatch.setattr(settings, "X_CLIP_PROVIDER", provider)
    result = await tweet_fetch.fetch_tweet_markdown("500")
    assert "Thread by @alice (2 posts)" in result["markdown"]
    assert [str(r.url) for r in requests] == [
        f"https://{host}/twitter/tweets?tweet_ids=500",
        f"https://{host}/twitter/tweet/thread_context?tweetId=500",
        f"https://{host}/twitter/tweet/thread_context?tweetId=500&cursor=p2",
    ]
    assert all(r.headers["X-API-Key"] == key for r in requests)


@pytest.mark.asyncio
async def test_no_fallback_for_missing_key_or_unknown_provider(monkeypatch, requests):
    monkeypatch.setattr(settings, "X_CLIP_PROVIDER", "blipbird")
    monkeypatch.setattr(settings, "BLIPBIRD_API_KEY", " ")
    with pytest.raises(RuntimeError, match="BLIPBIRD_API_KEY"):
        await tweet_fetch.fetch_tweet_markdown("500")
    monkeypatch.setattr(settings, "X_CLIP_PROVIDER", "other")
    with pytest.raises(RuntimeError, match="X_CLIP_PROVIDER"):
        await tweet_fetch.fetch_tweet_markdown("500")
    assert not requests


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "body", "error"),
    [
        (410, {"code": "service_discontinued"}, "410"),
        (200, {"status": "error", "message": "no balance"}, "request failed"),
        (200, {"tweets": [{"id": "999"}]}, "unavailable"),
    ],
)
async def test_failed_read_cannot_create_a_misleading_clip(status, body, error):
    def handle(request):
        return httpx.Response(status, json=body)

    async with httpx.AsyncClient(
        base_url="https://api.twitterapi.io", transport=httpx.MockTransport(handle)
    ) as client:
        with pytest.raises(RuntimeError, match=error):
            await tweet_fetch._fetch_tweet(client, "500")
