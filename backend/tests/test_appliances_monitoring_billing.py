from tests.conftest import login_headers


def test_appliance_crud_and_estimates(client):
    headers = login_headers(client, "home@example.com")

    create_res = client.post(
        "/api/v1/appliances",
        json={
            "name": "Guest Room Dehumidifier",
            "category": "Other appliances",
            "rated_power_watts": 500,
            "daily_operating_hours": 4,
            "efficiency_rating": "A",
            "standby_watts": 2,
        },
        headers=headers,
    )
    assert create_res.status_code == 201
    app_data = create_res.json()
    assert app_data["estimated_daily_kwh"] > 0
    app_id = app_data["id"]

    upd_res = client.put(
        f"/api/v1/appliances/{app_id}",
        json={"daily_operating_hours": 6},
        headers=headers,
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["daily_operating_hours"] == 6

    del_res = client.delete(f"/api/v1/appliances/{app_id}", headers=headers)
    assert del_res.status_code == 204


def test_monitoring_granularities_and_sensor_ingestion(client):
    headers = login_headers(client, "home@example.com")

    for gran in ("hourly", "daily", "weekly", "monthly", "yearly"):
        res = client.get(f"/api/v1/analytics/monitoring?granularity={gran}", headers=headers)
        assert res.status_code == 200
        assert res.json()["granularity"] == gran

    # Ingest a real smart meter reading (is_simulated=False)
    ingest = client.post(
        "/api/v1/readings",
        json={
            "power_kw": 2.4,
            "energy_kwh": 2.4,
            "source_type": "smart_meter",
            "sensor_id": "SM-HOME-99",
            "is_simulated": False,
        },
        headers=headers,
    )
    assert ingest.status_code == 201
    assert ingest.json()["is_simulated"] is False

    real_only = client.get("/api/v1/readings?is_simulated=false", headers=headers)
    assert real_only.status_code == 200
    assert any(r["sensor_id"] == "SM-HOME-99" for r in real_only.json())


def test_deterministic_bill_calculator_and_tariff(client):
    headers = login_headers(client, "home@example.com")

    calc = client.post(
        "/api/v1/billing/calculate",
        json={
            "total_kwh": 500,
            "peak_kwh": 100,
            "rate_per_kwh": 0.15,
            "peak_rate_per_kwh": 0.25,
            "fixed_monthly_charge": 10.0,
            "additional_charges": 5.0,
            "tax_percent": 10.0,
            "save_bill": True,
        },
        headers=headers,
    )
    assert calc.status_code == 200
    body = calc.json()
    # 400 * 0.15 + 100 * 0.25 = 85.0 energy + 10 + 5 = 100 subtotal + 10% tax = 110.0
    assert body["energy_charge"] == 85.0
    assert body["tax_amount"] == 10.0
    assert body["total_amount"] == 110.0
    assert body["saved_bill_id"] is not None
