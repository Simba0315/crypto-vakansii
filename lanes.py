#!/usr/bin/env python3
"""Who waits when the server has more job pages to draw than it can: the lanes of serve.py, and the page it answers with while it is busy.

24 Dec 2026, 03:23-04:02 UTC: a program asked for job pages 65 times a second from about 7,000 addresses, each a few times, every one signed
as an ordinary Chrome. serve.py draws about 22 pages a second, so for forty minutes one job page in four was answered "Busy for a moment":
26,000 times to that program and also to people, to Googlebot and to the assistants, 3,100 of them. A limit per address does nothing here.
The program gives itself away: Chrome names itself in the sec-ch-ua header of every request it makes over https, and the program, signed
"Chrome/154", did not (243 of 270 job pages asked for in twelve seconds). Nobody is turned away for it: such requests get their pages from
MASKED_MAX of the places, and the rest stay free for people, search engines and assistants, who came first."""
import re

MASKED_MAX = 4
NAMED = re.compile(r"compatible;|bot\b|bot/|crawler|spider|google|bing|gpt|openai|claude|anthropic|perplexity|meta-|facebook|slack|whatsapp|telegram|discord|lighthouse", re.I)


FIRST_MAX = 12
# An assistant reading a page for the person it is talking to, and the two search engines people come from. 25 Dec 2026, 07 UTC: 361 of the 830
# pages ChatGPT asked for were refused, because crawlers that nobody waits for (Perplexity's alone 5,000 pages an hour) stood in every place.
FIRST = re.compile(r"ChatGPT-User|Claude-User|Perplexity-User|MistralAI-User|Googlebot|Google-InspectionTool|bingbot", re.I)


def first(headers, address=""):
    """Does a person wait for this page (their browser, or an assistant they are talking to), or a search engine that sends people? Such a request
    has FIRST_MAX places of its own, beside the common ones."""
    ua = headers.get("User-Agent") or ""
    return bool(FIRST.search(ua) or ua.startswith("Mozilla/") and not NAMED.search(ua) and not masked(headers, address))


def masked(headers, address=""):
    """Is it a program signed as Chrome? headers: anything with .get(name). Not one that says who it is, not a visit from a link (a referrer
    or a utm_ mark), not Safari or Firefox, which never send sec-ch-ua, and not Chrome on an iPhone, which is Safari inside (CriOS)."""
    ua = headers.get("User-Agent") or ""
    return bool("Chrome/" in ua and not NAMED.search(ua) and not headers.get("sec-ch-ua") and not headers.get("Referer") and "utm_" not in address)


# Until 24 Dec 2026 a person got one line of plain text and no way on (a walk through the site met it three times). The page asks again by
# itself after five seconds; the two links work without scripts. An empty href is the page's own address.
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="refresh" content="5"><title>One moment</title><style>:root{color-scheme:light dark}'
        'body{margin:0;min-height:100vh;display:grid;place-items:center;font:17px/1.6 system-ui,sans-serif;background:#fafaf8;color:#111}'
        'main{max-width:26rem;padding:24px}h1{font-size:28px;line-height:1.15;margin:0 0 8px}p{margin:0 0 20px;color:#555}'
        'a{display:inline-block;margin:0 8px 8px 0;padding:12px 20px;border-radius:99px;border:1px solid #cfcfc8;color:inherit;text-decoration:none}'
        'a.go{background:#111;border-color:#111;color:#fff}'
        '@media(prefers-color-scheme:dark){body{background:#111;color:#f4f4f2}p{color:#b5b5b0}a{border-color:#444}a.go{background:#f4f4f2;color:#111}}</style></head>'
        '<body><main><h1>One moment</h1><p>The site is busy. This page opens by itself in five seconds.</p>'
        '<a class="go" href="">Open it now</a><a href="%s/jobs/">Search all jobs</a></main></body></html>')


def page(base=""):
    return PAGE % base


def whole(base=""):
    """The same answer with its head, as bytes, for a connection that is turned away before a handler sees it."""
    body = page(base).encode("utf-8")
    return (b"HTTP/1.1 503 Service Unavailable\r\nContent-Type: text/html; charset=utf-8\r\nRetry-After: 5\r\nCache-Control: no-store\r\n"
            b"Content-Length: %d\r\nConnection: close\r\n\r\n" % len(body)) + body


def _test():
    win = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"
    hint = {"sec-ch-ua": '"Chromium";v="154", "Google Chrome";v="154"'}
    assert masked({"User-Agent": win})
    assert masked({"User-Agent": win}, "/job/nurse-x/")
    for ok in ({"User-Agent": win, **hint}, {"User-Agent": win, "Referer": "https://www.google.com/"}, {}, {"User-Agent": "curl/8.7.1"},
               {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 20_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/20.1 Mobile/15E148 Safari/604.1"},
               {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 20_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/154.0.0.0 Mobile/15E148 Safari/604.1"},
               {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:150.0) Gecko/20100101 Firefox/150.0"},
               {"User-Agent": "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"},
               {"User-Agent": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/116.0.0.0 Safari/537.36"},
               {"User-Agent": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot"},
               {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36; compatible; OAI-SearchBot/1.3; +https://openai.com/searchbot"},
               {"User-Agent": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)"}):
        assert not masked(ok), ok
    assert not masked({"User-Agent": win}, "/job/nurse-x/?utm_source=chatgpt.com")
    for ua, yes in (("Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot", True), ("Claude-User/1.0", True),
                    ("Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/116.0.0.0 Safari/537.36", True),
                    ("Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", False), ("GPTBot/1.3", False), (win, False), ("", False)):
        assert first({"User-Agent": ua}) is yes, ua
    assert first({"User-Agent": win, **hint}) and first({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:150.0) Gecko/20100101 Firefox/150.0"})
    w = whole("/x"); head, body = w.split(b"\r\n\r\n", 1)
    assert int(re.search(rb"Content-Length: (\d+)", head)[1]) == len(body) and b'href="/x/jobs/"' in body and b'content="5"' in body
    print("lanes.py: ok")


if __name__ == "__main__":
    _test()
