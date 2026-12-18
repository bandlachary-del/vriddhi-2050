from fastapi.testclient import TestClient
from adapters import inspect_domain_and_site
from agents_registry import AGENTS_2050
from main import app, engine


def setup_function():
    engine.reset_for_tests(initial_credits=1000, safe_mode=True, mock_mode=True)


def test_twelve_agents_registered():
    assert len(AGENTS_2050) == 12


def test_job_lifecycle_and_credit_refund_on_failure():
    client = TestClient(app)

    res = client.post("/jobs", json={"agent_id": 4, "payload": {"target": "example.com"}, "credit_cost": 25})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "queued_safe_mode"
    assert data["credits_remaining"] == 975

    fail_res = client.post(f"/jobs/{data['id']}/run?force_fail=true")
    assert fail_res.status_code == 200
    assert fail_res.json()["status"] == "failed_refunded"
    assert fail_res.json()["credits_remaining"] == 1000


def test_omni_route_dispatch_queues_safely():
    client = TestClient(app)
    res = client.post(
        "/omni-route/dispatch",
        json={"channel": "whatsapp", "recipient": "+918121921246", "message": "Audit preview ready"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "queued_safe_mode"
    assert body["credits_remaining"] == 998


def test_live_adapter_handles_invalid_domain_gracefully():
    out = inspect_domain_and_site(target="nonexistent-vriddhi-test-domain-xyz.invalid", mock_mode=False)
    assert out["mode"] == "live"
    assert out["dns_resolved"] is False
    assert out["seo_score"] == 0
