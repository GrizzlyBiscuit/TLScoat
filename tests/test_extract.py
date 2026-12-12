"""Extraction tests against local fixtures — never live sites in CI."""
from tlscoat.client import _extract_embedded_json, _extract_json_ld

HTML = """
<html><head>
<script type="application/ld+json">{"@type":"Product","name":"Gloves"}</script>
<script id="__NEXT_DATA__" type="application/json">{"props":{"price":177.99}}</script>
</head><body>hi</body></html>
"""


def test_json_ld():
    assert _extract_json_ld(HTML)[0]["name"] == "Gloves"


def test_embedded():
    assert _extract_embedded_json(HTML)[0]["props"]["price"] == 177.99


def test_garbage_is_skipped():
    assert _extract_json_ld('<script type="application/ld+json">nope</script>') == []
