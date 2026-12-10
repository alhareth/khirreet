import httpx

from pipeline.fetch import PoliteFetcher


def make(handler, **kw):
    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    slept = []
    f = PoliteFetcher("KhirreetBot/0.1", client=client, sleep=slept.append, clock=lambda: 0.0, **kw)
    return f, slept


def test_retries_then_succeeds():
    calls = {"n": 0}

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        calls["n"] += 1
        return httpx.Response(503) if calls["n"] < 2 else httpx.Response(200, text="<p>hi</p>")

    f, _ = make(handler, max_retries=2)
    r = f.get("https://example.org/program")
    assert r.ok and r.status == 200 and calls["n"] == 2


def test_gives_up_with_error():
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(500)

    f, _ = make(handler, max_retries=1)
    r = f.get("https://example.org/program")
    assert not r.ok and r.status == 500 and r.error == "HTTP 500"


def test_404_is_not_retried():
    calls = {"n": 0}

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        calls["n"] += 1
        return httpx.Response(404)

    f, _ = make(handler, max_retries=2)
    r = f.get("https://example.org/gone")
    assert r.status == 404 and calls["n"] == 1


def test_respects_robots_txt():
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private")
        return httpx.Response(200, text="ok")

    f, _ = make(handler)
    assert f.get("https://example.org/private/page").disallowed
    assert f.get("https://example.org/public").ok


def test_waits_between_requests_to_same_host():
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text="ok")

    f, slept = make(handler, delay=3)
    f.get("https://example.org/a")
    f.get("https://example.org/b")
    assert slept and all(s == 3 for s in slept)


def test_timeout_is_not_retried():
    calls = {"n": 0}

    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=req)

    f, _ = make(handler)
    res = f.get("https://slow.example/page")
    assert not res.ok and "ReadTimeout" in res.error and calls["n"] == 1


def test_unreachable_host_is_skipped():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        raise httpx.ConnectError("no route", request=req)

    f, _ = make(handler)
    res = f.get("https://down.example/page")
    assert not res.ok and "ConnectError" in res.error and calls["n"] == 1
