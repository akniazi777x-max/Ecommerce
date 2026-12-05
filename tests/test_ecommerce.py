import tempfile
from pathlib import Path

import pytest

from backend.app import create_app
from backend.database.db import db
from backend.database.seed import seed_database
from backend.models import Product
from backend.services.order_engine import (
    calculate_discount,
    calculate_order_subtotal,
    calculate_shipping,
    calculate_total,
    generate_customer_report,
    generate_product_report,
    generate_sales_report,
    process_all_orders,
    process_order,
    validate_order,
)


@pytest.fixture
def client():
    tmp_dir = tempfile.TemporaryDirectory()
    db_file = Path(tmp_dir.name) / "test_ecommerce.db"
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "SKIP_SEED": True,
        }
    )
    with app.app_context():
        db.create_all()
        seed_database()

    yield app.test_client()

    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
    tmp_dir.cleanup()


def _login(client, email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.get_json()["token"]


def test_preserved_business_rules_unit():
    products = {
        "P001": {"name": "Laptop", "price": 1200, "category": "Electronics", "stock": 5},
        "P002": {"name": "Mouse", "price": 25, "category": "Accessories", "stock": 10},
    }
    assert calculate_total(100, -10, 20) == 110.0
    assert calculate_discount(1000) == 150.0
    assert calculate_discount(500) == 50.0
    assert calculate_discount(200) == 10.0
    assert calculate_discount(199) == 0.0
    assert calculate_shipping(500) == 0.0
    assert calculate_shipping(499.99) == 20.0

    # Duplicate items exceeding stock must fail validation
    dup_order = {
        "order_id": "ORD-DUP",
        "customer": "Tester",
        "payment_status": "paid",
        "items": [
            {"product_id": "P001", "quantity": 3},
            {"product_id": "P001", "quantity": 3},
        ],
    }
    ok, msg = validate_order(dup_order, products)
    assert not ok
    assert "Insufficient stock" in msg

    # Bool quantity must fail
    bool_order = {
        "order_id": "ORD-BOOL",
        "customer": "Tester",
        "payment_status": "paid",
        "items": [{"product_id": "P002", "quantity": True}],
    }
    ok_bool, _ = validate_order(bool_order, products)
    assert not ok_bool

    # Pending order must not deduct stock
    pending_order = {
        "order_id": "ORD-P",
        "customer": "Ali",
        "payment_status": "pending",
        "items": [{"product_id": "P002", "quantity": 4}],
    }
    res_pending = process_order(pending_order, products)
    assert res_pending["status"] == "pending"
    assert products["P002"]["stock"] == 10

    # Paid order deducts stock
    paid_order = {
        "order_id": "ORD-PAID",
        "customer": "Ali",
        "payment_status": "paid",
        "items": [{"product_id": "P001", "quantity": 1}],
    }
    subtotal = calculate_order_subtotal(paid_order, products)
    assert subtotal == 1200.0
    res_all = process_all_orders([paid_order], products)
    assert res_all[0]["status"] == "paid"
    assert products["P001"]["stock"] == 4

    cust_sales, sorted_cust = generate_customer_report(res_all)
    assert cust_sales["Ali"] == 1020.0
    assert sorted_cust[0][0] == "Ali"

    prod_sales, top_ids, low_stock, cats, _ = generate_product_report(res_all, products)
    assert prod_sales["P001"] == 1
    assert "P001" in top_ids
    assert "Laptop" in low_stock
    assert "Electronics" in cats

    report = generate_sales_report(res_all, products)
    assert report["total_revenue"] == 1020.0


def test_auth_and_role_protection(client):
    # Register new customer
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Sara Khan",
            "email": "sara@example.com",
            "password": "Password123",
            "phone": "+1-555-0111",
        },
    )
    assert reg.status_code == 201
    cust_token = reg.get_json()["token"]

    # Customer cannot access admin routes
    r_dash = client.get(
        "/api/admin/dashboard", headers={"Authorization": f"Bearer {cust_token}"}
    )
    assert r_dash.status_code == 403

    # Unauthenticated cannot access admin routes
    r_unauth = client.get("/api/admin/dashboard")
    assert r_unauth.status_code == 401

    # Admin can access admin routes
    admin_token = _login(client, "admin@novatech.shop", "Admin@123")
    r_admin = client.get(
        "/api/admin/dashboard", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert r_admin.status_code == 200
    assert r_admin.get_json()["overview"]["total_orders"] == 3


def test_catalog_search_filters_and_checkout_inventory(client):
    # Search and filter
    res = client.get("/api/products?search=Laptop&category=electronics&in_stock=true")
    assert res.status_code == 200
    data = res.get_json()
    assert data["total"] == 1
    assert data["products"][0]["sku"] == "P001"
    assert data["products"][0]["stock"] == 9

    # Cart preview calculation
    preview = client.post(
        "/api/cart/preview",
        json={"items": [{"product_id": "P001", "quantity": 1}]},
    ).get_json()
    assert preview["subtotal"] == 1200.0
    assert preview["discount"] == 180.0
    assert preview["shipping"] == 0.0
    assert preview["total"] == 1020.0

    # Login as Ali and place COD order -> pending, no stock deduction
    ali_token = _login(client, "ali@example.com", "Customer@123")
    cod_res = client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {ali_token}"},
        json={
            "customer_name": "Ali",
            "customer_email": "ali@example.com",
            "customer_phone": "+1-555-0142",
            "payment_method": "cod",
            "shipping_address": {"street_address": "742 Tech Park", "city": "Austin"},
            "items": [{"product_id": "P004", "quantity": 2}],
        },
    )
    assert cod_res.status_code == 201
    cod_order = cod_res.get_json()["order"]
    assert cod_order["payment_status"] == "pending"
    assert cod_order["stock_deducted"] is False

    # Stock for P004 remains 14
    p4 = client.get("/api/products/P004").get_json()["product"]
    assert p4["stock"] == 14

    # Admin confirms COD payment -> stock becomes 12
    admin_token = _login(client, "admin@novatech.shop", "Admin@123")
    confirm_res = client.patch(
        f"/api/admin/orders/{cod_order['id']}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"payment_status": "paid"},
    )
    assert confirm_res.status_code == 200
    assert confirm_res.get_json()["order"]["stock_deducted"] is True
    p4_after = client.get("/api/products/P004").get_json()["product"]
    assert p4_after["stock"] == 12

    # Simulated declined payment does not create order or deduct stock
    fail_res = client.post(
        "/api/orders",
        headers={"Authorization": f"Bearer {ali_token}"},
        json={
            "customer_name": "Ali",
            "customer_email": "ali@example.com",
            "customer_phone": "+1-555-0142",
            "payment_method": "test_card",
            "payment_simulation": "fail",
            "shipping_address": {"street_address": "742 Tech Park", "city": "Austin"},
            "items": [{"product_id": "P004", "quantity": 1}],
        },
    )
    assert fail_res.status_code == 400
    assert client.get("/api/products/P004").get_json()["product"]["stock"] == 12

    # Negative stock blocked in admin inventory endpoint
    neg_res = client.patch(
        f"/api/admin/products/{p4_after['id']}/stock",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"stock": -5},
    )
    assert neg_res.status_code == 400
