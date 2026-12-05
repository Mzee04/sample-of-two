import pytest

from sot.claim.extract import extract, normalize


@pytest.mark.parametrize(("raw", "effect"), [
    ("2x", 0.5), ("40%", 0.4), ("~50x faster", 0.98),
    ("from 1.2s to 0.4s", 2 / 3), ("from 2 ms to 500 µs", 0.75),
    ("5% slower", -0.05), ("not measured", None),
])
def test_magnitude(raw, effect):
    assert normalize(raw) == (pytest.approx(effect) if effect is not None else None)


def test_primary_claim_extraction():
    result = extract("nx.is_connected ran 25% faster on a path")
    assert result["apis"] == ["is_connected"]
    assert result["effect"] == 0.25
