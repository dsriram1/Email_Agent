from agent import parse, select
RSS = b"""<rss><channel>
<item><title>Docker release</title><link>https://a</link><description>&lt;p&gt;devops&lt;/p&gt;</description></item>
<item><title>Cooking tips</title><link>https://b</link><description>soup</description></item>
</channel></rss>"""
cfg = {"keywords": {"docker": 2}, "min_score": 3, "max_items": 5}
got = select(list(parse(RSS)), cfg, set())
assert [a["link"] for a in got] == ["https://a"]
assert got[0]["summary"] == "devops"
print("email agent OK")
