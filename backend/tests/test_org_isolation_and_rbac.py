from tests.conftest import login_headers


def test_organization_data_isolation(client):
    home_headers = login_headers(client, "home@example.com")
    corp_headers = login_headers(client, "admin@apextech.example.com")

    corp_org = client.get("/api/v1/organizations/current", headers=corp_headers).json()
    corp_org_id = corp_org["id"]

    # Household user must be forbidden from accessing Apex Tech via header spoofing
    cross_access = client.get(
        "/api/v1/analytics/dashboard",
        headers={**home_headers, "X-Organization-Id": str(corp_org_id)},
    )
    assert cross_access.status_code == 403


def test_role_based_access_control(client):
    emp_headers = login_headers(client, "employee@apextech.example.com")
    admin_headers = login_headers(client, "admin@apextech.example.com")
    sys_headers = login_headers(client, "sysadmin@example.com")

    # Employee cannot create departments or list all system users
    dept_res = client.post(
        "/api/v1/organizations/departments",
        json={"name": "Unauthorized Dept", "monthly_budget_kwh": 1000},
        headers=emp_headers,
    )
    assert dept_res.status_code == 403
    assert client.get("/api/v1/users", headers=emp_headers).status_code == 403

    # Company admin can create building, department, and view employees
    bld = client.post(
        "/api/v1/organizations/buildings",
        json={"name": "R&D Annex", "code": "RDA", "energy_budget_kwh": 3200},
        headers=admin_headers,
    )
    assert bld.status_code == 201
    assert client.get("/api/v1/organizations/employees", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/users", headers=admin_headers).status_code == 403

    # System admin can list platform users
    users_res = client.get("/api/v1/users", headers=sys_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) >= 4
