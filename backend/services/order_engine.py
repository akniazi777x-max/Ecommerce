"""
Core E-Commerce Order Processing Engine.

Preserves and integrates all 10 business-logic functions and rules from the
original `ecommerce.py` module, and connects them directly to SQLAlchemy models
for persistent database order processing and live reporting.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.database.db import db
from backend.models import Order, OrderItem, Payment, Product


# ---------------------------------------------------------
# 1. HELPER FUNCTION (*args) - Preserved from ecommerce.py
# ---------------------------------------------------------
def calculate_total(*values):
    """Accepts multiple numbers and returns their sum."""
    total = 0
    for value in values:
        total += value
    return round(float(total), 2)


# ---------------------------------------------------------
# 2. CALCULATE SUBTOTAL - Preserved from ecommerce.py
# ---------------------------------------------------------
def calculate_order_subtotal(order, products):
    subtotal = 0
    for item in order.get("items", []):
        product_id = item.get("product_id")
        quantity = item.get("quantity", 0)
        if product_id in products:
            price = products[product_id]["price"]
            subtotal += price * quantity
    return round(float(subtotal), 2)


# ---------------------------------------------------------
# 3. CALCULATE DISCOUNT - Preserved from ecommerce.py
# ---------------------------------------------------------
def calculate_discount(subtotal):
    if subtotal >= 1000:
        return round(float(subtotal * 0.15), 2)
    elif subtotal >= 500:
        return round(float(subtotal * 0.10), 2)
    elif subtotal >= 200:
        return round(float(subtotal * 0.05), 2)
    else:
        return 0.0


# ---------------------------------------------------------
# 4. CALCULATE SHIPPING - Preserved from ecommerce.py
# ---------------------------------------------------------
def calculate_shipping(subtotal):
    if subtotal >= 500:
        return 0.0
    else:
        return 20.0


# ---------------------------------------------------------
# 5. VALIDATE ORDER - Preserved from ecommerce.py
# ---------------------------------------------------------
def validate_order(order, products):
    if not products:
        return False, "Product inventory is empty"

    if not isinstance(order, dict):
        return False, "Invalid order format"

    if not order.get("customer"):
        return False, "Customer name is missing"

    if not order.get("order_id"):
        return False, "Order ID is missing"

    payment_status = order.get("payment_status")
    if payment_status not in ["paid", "pending"]:
        return False, "Invalid payment status"

    items = order.get("items")
    if not isinstance(items, list) or len(items) == 0:
        return False, "Order has no items"

    requested_stock = {}
    for item in items:
        if not isinstance(item, dict):
            return False, "Invalid item format"

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        if product_id not in products:
            return False, f"Unknown product ID: {product_id}"

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return False, "Quantity must be an integer"

        if quantity <= 0:
            return False, "Quantity must be greater than zero"

        requested_stock[product_id] = requested_stock.get(product_id, 0) + quantity

    for product_id, quantity in requested_stock.items():
        available_stock = products[product_id]["stock"]
        if quantity > available_stock:
            return False, (
                f"Insufficient stock for {products[product_id]['name']}. "
                f"Available: {available_stock}, Requested: {quantity}"
            )

    return True, "Order is valid"


# ---------------------------------------------------------
# 6. PROCESS SINGLE ORDER - Preserved from ecommerce.py
# ---------------------------------------------------------
def process_order(order, products, **options):
    include_shipping = options.get("include_shipping", True)
    apply_discount = options.get("apply_discount", True)

    is_valid, message = validate_order(order, products)

    if not is_valid:
        return {
            "order_id": order.get("order_id", "Unknown"),
            "customer": order.get("customer", "Unknown"),
            "status": "rejected",
            "reason": message,
            "subtotal": 0,
            "discount": 0,
            "shipping": 0,
            "total": 0,
            "items": [],
        }

    subtotal = calculate_order_subtotal(order, products)
    discount = calculate_discount(subtotal) if apply_discount else 0.0
    shipping = calculate_shipping(subtotal) if include_shipping else 0.0
    total = calculate_total(subtotal, -discount, shipping)

    payment_status = order["payment_status"]

    if payment_status == "paid":
        for item in order["items"]:
            product_id = item["product_id"]
            quantity = item["quantity"]
            products[product_id]["stock"] -= quantity
        status = "paid"
    else:
        status = "pending"

    return {
        "order_id": order["order_id"],
        "customer": order["customer"],
        "status": status,
        "reason": "",
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
        "items": order["items"],
    }


# ---------------------------------------------------------
# 7. PROCESS ALL ORDERS - Preserved from ecommerce.py
# ---------------------------------------------------------
def process_all_orders(orders, products, **options):
    processed_orders = []
    for order in orders:
        result = process_order(order, products, **options)
        processed_orders.append(result)
    return processed_orders


# ---------------------------------------------------------
# 8. CUSTOMER REPORT - Preserved from ecommerce.py
# ---------------------------------------------------------
def generate_customer_report(processed_orders):
    customer_sales = {}
    for order in processed_orders:
        if order["status"] == "paid":
            customer = order["customer"]
            total = order["total"]
            customer_sales[customer] = round(
                customer_sales.get(customer, 0.0) + total, 2
            )

    sorted_customers = sorted(
        customer_sales.items(), key=lambda item: item[1], reverse=True
    )
    return customer_sales, sorted_customers


# ---------------------------------------------------------
# 9. PRODUCT REPORT - Preserved from ecommerce.py
# ---------------------------------------------------------
def generate_product_report(processed_orders, products):
    product_sales = {}
    for order in processed_orders:
        if order["status"] == "paid":
            for item in order["items"]:
                product_id = item["product_id"]
                quantity = item["quantity"]
                product_sales[product_id] = (
                    product_sales.get(product_id, 0) + quantity
                )

    if product_sales:
        max_quantity = max(product_sales.values())
        top_product_ids = [
            product_id
            for product_id, quantity in product_sales.items()
            if quantity == max_quantity
        ]
    else:
        top_product_ids = []

    low_stock_products = [
        product["name"]
        for product in products.values()
        if product["stock"] <= 5
    ]

    categories = {product["category"] for product in products.values()}

    sorted_products = sorted(
        product_sales.items(), key=lambda item: item[1], reverse=True
    )
    return (
        product_sales,
        top_product_ids,
        low_stock_products,
        categories,
        sorted_products,
    )


# ---------------------------------------------------------
# 10. COMPLETE SALES REPORT - Preserved & returned as dict
# ---------------------------------------------------------
def generate_sales_report(processed_orders, products, print_report=False):
    total_orders = len(processed_orders)
    paid_orders = [o for o in processed_orders if o["status"] == "paid"]
    pending_orders = [o for o in processed_orders if o["status"] == "pending"]
    rejected_orders = [o for o in processed_orders if o["status"] == "rejected"]

    total_revenue = round(sum(o["total"] for o in paid_orders), 2)
    total_discount = round(sum(o["discount"] for o in paid_orders), 2)
    total_shipping = round(sum(o["shipping"] for o in paid_orders), 2)

    customer_sales, sorted_customers = generate_customer_report(processed_orders)
    (
        product_sales,
        top_product_ids,
        low_stock_products,
        categories,
        sorted_products,
    ) = generate_product_report(processed_orders, products)

    top_customer = sorted_customers[0][0] if sorted_customers else "None"

    if top_product_ids:
        top_products = [
            products[pid]["name"] if pid in products else pid
            for pid in top_product_ids
        ]
        top_product = ", ".join(top_products)
    else:
        top_product = "None"

    if print_report:
        print("\n========== SALES REPORT ==========")
        print(f"Total Orders: {total_orders}")
        print(f"Paid Orders: {len(paid_orders)}")
        print(f"Pending Orders: {len(pending_orders)}")
        print(f"Rejected Orders: {len(rejected_orders)}")
        print(f"Total Revenue: ${total_revenue:.2f}")
        print(f"Total Discount: ${total_discount:.2f}")
        print(f"Total Shipping: ${total_shipping:.2f}")
        print(f"Top Customer: {top_customer}")
        print(f"Top Selling Product: {top_product}")

    return {
        "total_orders": total_orders,
        "paid_orders_count": len(paid_orders),
        "pending_orders_count": len(pending_orders),
        "rejected_orders_count": len(rejected_orders),
        "total_revenue": total_revenue,
        "total_discount": total_discount,
        "total_shipping": total_shipping,
        "top_customer": top_customer,
        "top_product": top_product,
        "top_product_ids": top_product_ids,
        "low_stock_products": low_stock_products,
        "categories": sorted(categories),
        "customer_sales": customer_sales,
        "sorted_customers": [
            {"customer": name, "total_spent": round(float(amount), 2)}
            for name, amount in sorted_customers
        ],
        "product_sales": product_sales,
        "sorted_products": [
            {
                "product_id": pid,
                "name": products[pid]["name"] if pid in products else pid,
                "units_sold": qty,
                "revenue": round(
                    float(qty * (products[pid]["price"] if pid in products else 0)), 2
                ),
            }
            for pid, qty in sorted_products
        ],
    }


# ---------------------------------------------------------
# DATABASE INTEGRATION ADAPTERS
# ---------------------------------------------------------
def build_products_dict_from_db(include_inactive: bool = False) -> dict[str, dict[str, Any]]:
    """Build an ecommerce.py-compatible products dictionary from SQLAlchemy Product rows."""
    query = Product.query
    if not include_inactive:
        query = query.filter_by(is_active=True)

    products_dict: dict[str, dict[str, Any]] = {}
    for p in query.all():
        products_dict[p.sku] = {
            "db_id": p.id,
            "name": p.name,
            "price": float(p.price),
            "category": p.category_rel.name if p.category_rel else "Uncategorized",
            "stock": int(p.stock),
        }
    return products_dict


def build_processed_orders_from_db() -> list[dict[str, Any]]:
    """Convert persisted DB orders into the structure consumed by report generators."""
    orders = Order.query.order_by(Order.created_at.desc()).all()
    processed: list[dict[str, Any]] = []
    for o in orders:
        if o.order_status == "rejected" or o.payment_status == "rejected":
            status = "rejected"
        elif o.payment_status == "paid" and o.order_status != "cancelled":
            status = "paid"
        elif o.payment_status == "failed":
            status = "rejected"
        else:
            status = "pending"

        processed.append(
            {
                "order_id": o.order_code,
                "customer": o.customer_name,
                "status": status,
                "reason": o.rejection_reason or "",
                "subtotal": float(o.subtotal),
                "discount": float(o.discount),
                "shipping": float(o.shipping),
                "total": float(o.total),
                "items": [
                    {"product_id": item.product_sku, "quantity": int(item.quantity)}
                    for item in o.items
                ],
            }
        )
    return processed


def generate_next_order_code() -> str:
    """Generate sequential readable order IDs like ORD004, ORD005..."""
    latest = Order.query.order_by(Order.id.desc()).first()
    next_num = (latest.id + 1) if latest else 1
    code = f"ORD{next_num:03d}"
    while Order.query.filter_by(order_code=code).first() is not None:
        next_num += 1
        code = f"ORD{next_num:03d}"
    return code


def normalize_order_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Resolve incoming item identifiers (numeric DB id or SKU like 'P001') to product SKUs
    while keeping duplicate items intact so validate_order can safely accumulate them.
    """
    normalized: list[dict[str, Any]] = []
    for raw in raw_items or []:
        if not isinstance(raw, dict):
            normalized.append(raw)
            continue

        pid = raw.get("product_id") or raw.get("sku")
        sku = pid
        if isinstance(pid, int) or (isinstance(pid, str) and pid.isdigit()):
            db_prod = db.session.get(Product, int(pid))
            if db_prod and db_prod.is_active:
                sku = db_prod.sku
        normalized.append({"product_id": sku, "quantity": raw.get("quantity")})
    return normalized


def preview_order_totals(raw_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate live subtotal, discount, shipping, and total using ecommerce.py rules."""
    products_dict = build_products_dict_from_db()
    items = normalize_order_items(raw_items)
    mock_order = {
        "order_id": "PREVIEW",
        "customer": "Preview",
        "payment_status": "pending",
        "items": items,
    }
    is_valid, message = validate_order(mock_order, products_dict)
    subtotal = calculate_order_subtotal(mock_order, products_dict)
    discount = calculate_discount(subtotal)
    shipping = calculate_shipping(subtotal) if subtotal > 0 else 0.0
    total = calculate_total(subtotal, -discount, shipping) if subtotal > 0 else 0.0

    discount_rate = 0
    if subtotal >= 1000:
        discount_rate = 15
    elif subtotal >= 500:
        discount_rate = 10
    elif subtotal >= 200:
        discount_rate = 5

    return {
        "valid": is_valid,
        "message": message,
        "subtotal": subtotal,
        "discount": discount,
        "discount_rate": discount_rate,
        "shipping": shipping,
        "total": total,
        "free_shipping_threshold": 500.0,
        "amount_to_free_shipping": max(0.0, round(500.0 - subtotal, 2)),
    }


def create_and_process_db_order(
    *,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    raw_items: list[dict[str, Any]],
    payment_method: str,
    payment_simulation: str = "success",
    shipping_address: dict[str, Any] | None = None,
    user_id: int | None = None,
    address_id: int | None = None,
    notes: str = "",
    explicit_order_code: str | None = None,
) -> tuple[bool, str, Order | None]:
    """
    Validate, price, and persist an order in SQLite using `process_order`.
    Deducts inventory ONLY when payment_status is confirmed as 'paid'.
    """
    from backend.services.payment_service import process_payment_intent

    products_dict = build_products_dict_from_db()
    normalized_items = normalize_order_items(raw_items)
    order_code = explicit_order_code or generate_next_order_code()

    # Determine initial payment status for order validation
    if payment_method == "cod":
        target_payment_status = "pending"
    elif payment_method == "test_card":
        target_payment_status = "paid" if payment_simulation == "success" else "pending"
    else:
        return False, f"Unsupported payment method: {payment_method}", None

    order_payload = {
        "order_id": order_code,
        "customer": (customer_name or "").strip(),
        "items": normalized_items,
        "payment_status": target_payment_status,
    }

    # Validate & process with the original ecommerce.py engine
    result = process_order(
        order_payload,
        products_dict,
        include_shipping=True,
        apply_discount=True,
    )

    if result["status"] == "rejected":
        return False, result["reason"], None

    # Execute payment gateway adapter (COD vs Simulated Gateway)
    payment_outcome = process_payment_intent(
        payment_method=payment_method,
        amount=result["total"],
        order_code=order_code,
        simulation_outcome=payment_simulation,
    )

    if payment_outcome["status"] == "failed":
        return (
            False,
            payment_outcome.get("message", "Simulated payment failed. Order was not charged."),
            None,
        )

    final_payment_status = payment_outcome["status"]  # 'paid' or 'pending'
    stock_deducted = final_payment_status == "paid"
    order_status = "processing" if final_payment_status == "paid" else "pending"

    # Build DB Order record
    order_obj = Order(
        order_code=order_code,
        user_id=user_id,
        customer_name=order_payload["customer"],
        customer_email=customer_email or "",
        customer_phone=customer_phone or "",
        address_id=address_id,
        shipping_address_snapshot=json.dumps(shipping_address or {}),
        subtotal=result["subtotal"],
        discount=result["discount"],
        shipping=result["shipping"],
        total=result["total"],
        order_status=order_status,
        payment_status=final_payment_status,
        stock_deducted=stock_deducted,
        notes=notes or "",
    )
    db.session.add(order_obj)
    db.session.flush()

    # Persist OrderItems and synchronize DB inventory if paid
    # Aggregate per-SKU quantities to update Product rows cleanly without negative inventory
    sku_quantities: dict[str, int] = {}
    for item in result["items"]:
        sku = item["product_id"]
        qty = int(item["quantity"])
        sku_quantities[sku] = sku_quantities.get(sku, 0) + qty

        prod_row = Product.query.filter_by(sku=sku).first()
        if not prod_row:
            db.session.rollback()
            return False, f"Product {sku} not found", None

        order_item = OrderItem(
            order_id=order_obj.id,
            product_id=prod_row.id,
            product_sku=prod_row.sku,
            product_name=prod_row.name,
            unit_price=float(prod_row.price),
            quantity=qty,
            line_total=round(float(prod_row.price) * qty, 2),
        )
        db.session.add(order_item)

    if stock_deducted:
        for sku, total_qty in sku_quantities.items():
            prod_row = Product.query.filter_by(sku=sku).first()
            if prod_row.stock < total_qty:
                db.session.rollback()
                return (
                    False,
                    f"Insufficient stock for {prod_row.name}. Available: {prod_row.stock}",
                    None,
                )
            prod_row.stock = int(products_dict[sku]["stock"])
            prod_row.popularity += total_qty

    payment_record = Payment(
        order_id=order_obj.id,
        payment_method=payment_method,
        provider=payment_outcome["provider"],
        transaction_ref=payment_outcome["transaction_ref"],
        amount=result["total"],
        currency="USD",
        status=final_payment_status,
        metadata_json=json.dumps(payment_outcome.get("metadata", {})),
    )
    db.session.add(payment_record)
    db.session.commit()

    return True, "Order placed successfully", order_obj


def confirm_order_payment_and_deduct_stock(order_obj: Order) -> tuple[bool, str]:
    """
    When a pending order (e.g., Cash on Delivery) is marked as paid by admin,
    re-validate inventory via validate_order/process_order and deduct stock atomically.
    """
    if order_obj.stock_deducted:
        order_obj.payment_status = "paid"
        if order_obj.order_status == "pending":
            order_obj.order_status = "processing"
        db.session.commit()
        return True, "Payment confirmed (stock already deducted)."

    products_dict = build_products_dict_from_db(include_inactive=True)
    order_payload = {
        "order_id": order_obj.order_code,
        "customer": order_obj.customer_name,
        "payment_status": "paid",
        "items": [
            {"product_id": item.product_sku, "quantity": int(item.quantity)}
            for item in order_obj.items
        ],
    }

    result = process_order(order_payload, products_dict)
    if result["status"] == "rejected":
        return False, result["reason"]

    sku_quantities: dict[str, int] = {}
    for item in order_obj.items:
        sku_quantities[item.product_sku] = (
            sku_quantities.get(item.product_sku, 0) + int(item.quantity)
        )

    for sku, total_qty in sku_quantities.items():
        prod_row = Product.query.filter_by(sku=sku).first()
        if not prod_row or prod_row.stock < total_qty:
            db.session.rollback()
            return False, f"Insufficient stock for {sku}"
        prod_row.stock = int(products_dict[sku]["stock"])
        prod_row.popularity += total_qty

    order_obj.payment_status = "paid"
    order_obj.stock_deducted = True
    if order_obj.order_status == "pending":
        order_obj.order_status = "processing"

    if order_obj.payments:
        order_obj.payments[-1].status = "paid"
    else:
        db.session.add(
            Payment(
                order_id=order_obj.id,
                payment_method="cod",
                provider="cash_on_delivery",
                transaction_ref=f"COD-PAID-{uuid.uuid4().hex[:10].upper()}",
                amount=order_obj.total,
                currency="USD",
                status="paid",
                metadata_json=json.dumps({"confirmed_by_admin": True}),
            )
        )

    db.session.commit()
    return True, "Payment confirmed and inventory deducted."
