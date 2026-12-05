from sot.sie_client import SIE


def test_live_sdk_accepts_configured_transport(monkeypatch, tmp_path):
    monkeypatch.setenv("SIE_BASE_URL", "https://api.superlinked.com")
    monkeypatch.setenv("SIE_API_KEY", "unit-test-credential")
    client = SIE(tmp_path)
    try:
        assert client.real
        assert client.base == "https://api.superlinked.com"
    finally:
        client.client.close()


def test_classification_sends_named_groups(monkeypatch, tmp_path):
    client = SIE(tmp_path, client=object())
    captured = {}

    def capture(role, method, arguments, options):
        captured.update(options)
        return {}

    monkeypatch.setattr(client, "_call", capture)
    client.classify("A measured timing claim")
    assert captured["options"]["label_groups"]["performance"] == [
        "performance claim", "no performance claim"
    ]
