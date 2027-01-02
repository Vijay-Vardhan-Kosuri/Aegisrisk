def test_protected_endpoints_reject_missing_token(client):
    for path in [
        "/api/v1/dashboard",
        "/api/v1/customers",
        "/api/v1/loan-applications",
        "/api/v1/fraud-alerts",
        "/api/v1/portfolio",
        "/api/v1/reports",
        "/api/v1/audit-logs",
    ]:
        assert client.get(path).status_code == 401
