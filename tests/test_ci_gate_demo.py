def test_ci_gate_demonstration(client):
    assert client.get("/viikko5/health").status_code == 503
