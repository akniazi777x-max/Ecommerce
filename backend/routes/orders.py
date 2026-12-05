from flask import Blueprint, jsonify, request

from backend.models import Order
from backend.services.auth_service import get_current_user, login_required
from backend.services.order_engine import create_and_process_db_order, preview_order_totals
from backend.services.payment_service import get_available_payment_methods

orders_bp = Blueprint("orders", __name__, url_prefix="/api")


@orders_bp.get("/payment-methods")
def list_payment_methods():
    return jsonify({"payment_methods": get_available_payment_methods()})


@orders_bp.post("/cart/preview")
def preview_cart_totals():
    """
    Server-side calculation of subtotal, discount, shipping, and total
    using the original ecommerce.py rules.
    """
    data = request.get_json(silent=True) or {}
    items = data.get("items") or []
    if not isinstance(items, list):
        return jsonify({"error": "Items must be a list."}), 400

    summary = preview_order_totals(items)
    return jsonify(summary)


@orders_bp.post("/orders")
def place_order():
    """Place an order using validated server-side pricing, stock checks, and payment selection."""
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    customer_name = (data.get("customer_name") or (user.name if user else "")).strip()
    customer_email = (data.get("customer_email") or (user.email if user else "")).strip()
    customer_phone = (data.get("customer_phone") or (user.phone if user else "")).strip()
    items = data.get("items") or []
    payment_method = (data.get("payment_method") or "cod").strip()
    payment_simulation = (data.get("payment_simulation") or "success").strip()
    notes = (data.get("notes") or "").strip()

    shipping_address = data.get("shipping_address") or {}
    if not isinstance(shipping_address, dict):
        return jsonify({"error": "Invalid shipping address format."}), 400

    # Validate shipping address fields
    street = (shipping_address.get("street_address") or "").strip()
    city = (shipping_address.get("city") or "").strip()
    if not customer_name:
        return jsonify({"error": "Customer name is required."}), 400
    if not customer_email:
        return jsonify({"error": "Customer email is required."}), 400
    if not street or not city:
        return jsonify({"error": "Shipping street address and city are required."}), 400

    # Sanitize quantities to integers if numeric strings were sent? No, strictly check integer
    # so boolean/invalid values are rejected cleanly by validate_order, while supporting JSON ints.
    ok, message, order_obj = create_and_process_db_order(
        customer_name=customer_name,
        customer_email=customer_email,
        customer_phone=customer_phone,
        raw_items=items,
        payment_method=payment_method,
        payment_simulation=payment_simulation,
        shipping_address={
            "full_name": customer_name,
            "phone": customer_phone,
            "street_address": street,
            "city": city,
            "state": (shipping_address.get("state") or "").strip(),
            "postal_code": (shipping_address.get("postal_code") or "").strip(),
            "country": (shipping_address.get("country") or "United States").strip(),
        },
        user_id=user.id if user else None,
        notes=notes,
    )

    if not ok or not order_obj:
        return jsonify({"error": message}), 400

    return jsonify(
        {
            "message": message,
            "order": order_obj.to_dict(),
        }
    ), 201


@orders_bp.get("/orders")
@login_required
def get_customer_orders():
    """Return all orders belonging to the authenticated user."""
    user = get_current_user()
    orders = (
        Order.query.filter_by(user_id=user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return jsonify({"orders": [o.to_dict() for o in orders]})


@orders_bp.get("/orders/<order_ref>")
@login_required
def get_order_details(order_ref: str):
    """Return detailed view of a specific order owned by the user (or any order for admin)."""
    user = get_current_user()
    order = None
    if order_ref.isdigit():
        order = Order.query.filter_by(id=int(order_ref)).first()
    if not order:
        order = Order.query.filter_by(order_code=order_ref).first()

    if not order:
        return jsonify({"error": "Order not found."}), 404

    if user.role != "admin" and order.user_id != user.id:
        return jsonify({"error": "You are not authorized to view this order."}), 403

    return jsonify({"order": order.to_dict()})
