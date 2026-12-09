import json

from bzd import texts as T


def test_new_social_parsers():
    lemmy = {"posts": [{"post": {"name": "BTC down", "body": "panic", "published": "2026-12-09T10:00:00Z", "ap_id": "https://lemmy.world/post/1"}}]}
    far = {"result": {"casts": [{"text": "bullish", "timestamp": 1796810000000, "hash": "0xabcdef123456", "author": {"username": "a"}}]}}
    hn = {"hits": [{"title": "Recession fears", "created_at": "2026-12-09T09:00:00Z", "objectID": "7", "url": None}]}
    (t1, u1, x1), = T.parse_job("soc_lemmy_bitcoin", json.dumps(lemmy).encode())
    (t2, u2, x2), = T.parse_job("soc_farcaster_crypto", json.dumps(far).encode())
    (t3, u3, x3), = T.parse_job("soc_hn_recession", json.dumps(hn).encode())
    assert x1 == "BTC down. panic" and t1.year == 2026
    assert x2 == "bullish" and u2.startswith("https://warpcast.com/a/")
    assert x3 == "Recession fears" and u3.endswith("id=7")
