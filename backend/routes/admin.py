import json
import re

from flask import Blueprint, jsonify, request

from backend.database.db import db
from backend.models import Category, Order, Product, User
from backend.services.auth_service import admin_required
from backend.services.order_engine import (
    build_processed_orders_from_db,
    build_products_dict_from_db,
    confirm_order_payment_and_deduct_stock,
    generate_sales_report,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "item"


def _unique_product_slug(base_name: str, exclude_id: int | None = None) -> str:
    base = _slugify(base_name)
    slug = base
    counter = 2
    while True:
        existing = Product.query.filter_by(slug=slug).first()
        if not existing or existing.id == exclude_id:
            return slug
        slug = f"{base}-{counter}"
        counter += 1


def _next_sku() -> str:
    count = Product.query.count() + 1
    sku = f"P{count:03d}"
    while Product.query.filter_by(sku=sku).first() is not None:
        count += 1
        sku = f"P{count:03d}"
    return sku


# ---------------------------------------------------------
# DASHBOARD & REPORTS (Integrated with ecommerce.py)
# ---------------------------------------------------------
@admin_bp.get("/dashboard")
@admin_required
def get_dashboard():
    products_dict = build_products_dict_from_db(include_inactive=True)
    processed_orders = build_processed_orders_from_db()
    report = generate_sales_report(processed_orders, products_dict)

    total_customers = User.query.filter_by(role="customer").count()
    total_products = Product.query.filter_by(is_active=True).count()
    recent_orders = [
        o.to_dict(include_items=False)
        for o in Order.query.order_by(Order.created_at.desc()).limit(8).all()
    ]
    low_stock_items = [
        p.to_dict()
        for p in Product.query.filter(Product.is_active.is_(True), Product.stock <= 5)
        .order_by(Product.stock.asc())
        .all()
    ]

    return jsonify(
        {
            "overview": {
                "total_sales": report["total_revenue"],
                "total_orders": report["total_orders"],
                "paid_orders": report["paid_orders_count"],
                "pending_orders": report["pending_orders_count"],
                "rejected_orders": report["rejected_orders_count"],
                "total_customers": total_customers,
                "total_products": total_products,
                "total_discount": report["total_discount"],
                "total_shipping": report["total_shipping"],
                "low_stock_count": len(low_stock_items),
            },
            "recent_orders": recent_orders,
            "low_stock_items": low_stock_items,
            "report": report,
        }
    )


@admin_bp.get("/reports")
@admin_required
def get_sales_reports():
    products_dict = build_products_dict_from_db(include_inactive=True)
    processed_orders = build_processed_orders_from_db()
    report = generate_sales_report(processed_orders, products_dict)

    low_stock_details = [
        p.to_dict()
        for p in Product.query.filter(Product.is_active.is_(True), Product.stock <= 5)
        .order_by(Product.stock.asc())
        .all()
    ]
    report["low_stock_details"] = low_stock_details
    return jsonify({"report": report})


# ---------------------------------------------------------
# PRODUCTS & INVENTORY MANAGEMENT
# ---------------------------------------------------------
@admin_bp.get("/products")
@admin_required
def admin_list_products():
    include_inactive = request.args.get("include_inactive", "true").lower() == "true"
    query = Product.query
    if not include_inactive:
        query = query.filter_by(is_active=True)
    products = query.order_by(Product.id.asc()).all()
    return jsonify({"products": [p.to_dict() for p in products]})


@admin_bp.post("/products")
@admin_required
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    sku = (data.get("sku") or "").strip().upper() or _next_sku()
    category_id = data.get("category_id")
    category_name = (data.get("category") or "").strip()

    if not name:
        return jsonify({"error": "Product name is required."}), 400

    try:
        price = float(data.get("price"))
        stock = int(data.get("stock", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Price must be a number and stock must be an integer."}), 400

    if price <= 0:
        return jsonify({"error": "Price must be greater than 0."}), 400
    if stock < 0:
        return jsonify({"error": "Stock cannot be negative."}), 400

    if Product.query.filter_by(sku=sku).first():
        return jsonify({"error": f"SKU {sku} already exists."}), 409

    category = None
    if category_id:
        category = db.session.get(Category, int(category_id))
    elif category_name:
        category = Category.query.filter(Category.name.ilike(category_name)).first()
    if not category:
        return jsonify({"error": "Valid category is required."}), 400

    original_price = data.get("original_price")
    if original_price not in (None, ""):
        try:
            original_price = float(original_price)
        except (TypeError, ValueError):
            original_price = None
    else:
        original_price = None

    image_url = (data.get("image_url") or "/images/laptop.png").strip()
    gallery = data.get("gallery")
    if not isinstance(gallery, list) or not gallery:
        gallery = [image_url]

    product = Product(
        sku=sku,
        name=name,
        slug=_unique_product_slug(name),
        description=description,
        price=price,
        original_price=original_price,
        stock=stock,
        category_id=category.id,
        image_url=image_url,
        gallery_json=json.dumps(gallery),
        is_featured=bool(data.get("is_featured", False)),
        is_trending=bool(data.get("is_trending", False)),
        is_new_arrival=bool(data.get("is_new_arrival", True)),
        is_special_offer=bool(data.get("is_special_offer", False)),
        is_active=True,
    )
    db.session.add(product)
    db.session.commit()
    return jsonify({"message": "Product created.", "product": product.to_dict()}), 201


@admin_bp.put("/products/<int:product_id>")
@admin_required
def update_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": "Product not found."}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"error": "Product name cannot be empty."}), 400
        product.name = name
        product.slug = _unique_product_slug(name, exclude_id=product.id)

    if "description" in data:
        product.description = (data.get("description") or "").strip()

    if "price" in data:
        try:
            price = float(data["price"])
            if price <= 0:
                return jsonify({"error": "Price must be greater than 0."}), 400
            product.price = price
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid price value."}), 400

    if "original_price" in data:
        op = data["original_price"]
        if op in (None, "", 0):
            product.original_price = None
        else:
            try:
                product.original_price = float(op)
            except (TypeError, ValueError):
                return jsonify({"error": "Invalid original price."}), 400

    if "stock" in data:
        try:
            stock = int(data["stock"])
            if stock < 0:
                return jsonify({"error": "Stock cannot be negative."}), 400
            product.stock = stock
        except (TypeError, ValueError):
            return jsonify({"error": "Stock must be an integer."}), 400

    if "category_id" in data and data["category_id"]:
        cat = db.session.get(Category, int(data["category_id"]))
        if not cat:
            return jsonify({"error": "Category not found."}), 400
        product.category_id = cat.id

    if "image_url" in data and data["image_url"]:
        product.image_url = data["image_url"].strip()
        product.gallery_json = json.dumps([product.image_url])

    for flag in ("is_featured", "is_trending", "is_new_arrival", "is_special_offer", "is_active"):
        if flag in data:
            setattr(product, flag, bool(data[flag]))

    db.session.commit()
    return jsonify({"message": "Product updated.", "product": product.to_dict()})


@admin_bp.patch("/products/<int:product_id>/stock")
@admin_required
def update_product_stock(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": "Product not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        stock = int(data.get("stock"))
    except (TypeError, ValueError):
        return jsonify({"error": "Stock must be a valid integer."}), 400

    if stock < 0:
        return jsonify({"error": "Never allow negative inventory."}), 400

    product.stock = stock
    db.session.commit()
    return jsonify({"message": "Inventory updated.", "product": product.to_dict()})


@admin_bp.delete("/products/<int:product_id>")
@admin_required
def delete_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": "Product not found."}), 404

    # Soft-delete if referenced by historical orders so order history integrity is preserved
    if product.order_items:
        product.is_active = False
        db.session.commit()
        return jsonify({"message": "Product archived (referenced in order history)."})

    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": "Product deleted."})


# ---------------------------------------------------------
# CATEGORIES MANAGEMENT
# ---------------------------------------------------------
@admin_bp.post("/categories")
@admin_required
def create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    icon = (data.get("icon") or "fa-tag").strip()

    if not name:
        return jsonify({"error": "Category name is required."}), 400

    slug = _slugify(name)
    if Category.query.filter((Category.name.ilike(name)) | (Category.slug == slug)).first():
        return jsonify({"error": "Category already exists."}), 409

    cat = Category(name=name, slug=slug, description=description, icon=icon)
    db.session.add(cat)
    db.session.commit()
    return jsonify({"message": "Category created.", "category": cat.to_dict()}), 201


@admin_bp.put("/categories/<int:category_id>")
@admin_required
def update_category(category_id: int):
    cat = db.session.get(Category, category_id)
    if not cat:
        return jsonify({"error": "Category not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"error": "Category name cannot be empty."}), 400
        cat.name = name
        cat.slug = _slugify(name)
    if "description" in data:
        cat.description = (data.get("description") or "").strip()
    if "icon" in data:
        cat.icon = (data.get("icon") or "fa-tag").strip()

    db.session.commit()
    return jsonify({"message": "Category updated.", "category": cat.to_dict()})


@admin_bp.delete("/categories/<int:category_id>")
@admin_required
def delete_category(category_id: int):
    cat = db.session.get(Category, category_id)
    if not cat:
        return jsonify({"error": "Category not found."}), 404

    if cat.products.count() > 0:
        return jsonify(
            {"error": "Cannot delete category that still contains products."}
        ), 400

    db.session.delete(cat)
    db.session.commit()
    return jsonify({"message": "Category deleted."})


# ---------------------------------------------------------
# ORDERS & CUSTOMERS MANAGEMENT
# ---------------------------------------------------------
@admin_bp.get("/orders")
@admin_required
def admin_list_orders():
    status_filter = (request.args.get("order_status") or "").strip().lower()
    payment_filter = (request.args.get("payment_status") or "").strip().lower()

    query = Order.query
    if status_filter and status_filter != "all":
        query = query.filter(Order.order_status == status_filter)
    if payment_filter and payment_filter != "all":
        query = query.filter(Order.payment_status == payment_filter)

    orders = query.order_by(Order.created_at.desc()).all()
    return jsonify({"orders": [o.to_dict() for o in orders]})


@admin_bp.patch("/orders/<int:order_id>/status")
@admin_required
def admin_update_order_status(order_id: int):
    order = db.session.get(Order, order_id)
    if not order:
        return jsonify({"error": "Order not found."}), 404

    data = request.get_json(silent=True) or {}
    new_order_status = (data.get("order_status") or "").strip().lower()
    new_payment_status = (data.get("payment_status") or "").strip().lower()

    valid_order_statuses = {"pending", "processing", "shipped", "delivered", "cancelled"}
    valid_payment_statuses = {"pending", "paid", "failed", "refunded"}

    if new_payment_status:
        if new_payment_status not in valid_payment_statuses:
            return jsonify({"error": "Invalid payment status."}), 400

        if new_payment_status == "paid" and order.payment_status != "paid":
            ok, msg = confirm_order_payment_and_deduct_stock(order)
            if not ok:
                return jsonify({"error": msg}), 400
        else:
            order.payment_status = new_payment_status
            if order.payments:
                order.payments[-1].status = new_payment_status

    if new_order_status:
        if new_order_status not in valid_order_statuses:
            return jsonify({"error": "Invalid order status."}), 400

        # If cancelling an order whose stock was already deducted, optionally restock
        if (
            new_order_status == "cancelled"
            and order.order_status != "cancelled"
            and order.stock_deducted
        ):
            for item in order.items:
                prod = db.session.get(Product, item.product_id)
                if prod:
                    prod.stock += item.quantity
            order.stock_deducted = False

        order.order_status = new_order_status

    db.session.commit()
    return jsonify({"message": "Order status updated.", "order": order.to_dict()})


@admin_bp.get("/customers")
@admin_required
def admin_list_customers():
    users = User.query.filter_by(role="customer").order_by(User.created_at.desc()).all()
    customers_data = []
    for u in users:
        paid_orders = [
            o
            for o in u.orders
            if o.payment_status == "paid" and o.order_status != "cancelled"
        ]
        all_orders_count = u.orders.count()
        total_spent = round(sum(float(o.total) for o in paid_orders), 2)
        d = u.to_dict()
        d["order_count"] = all_orders_count
        d["paid_order_count"] = len(paid_orders)
        d["total_spent"] = total_spent
        customers_data.append(d)

    return jsonify({"customers": customers_data})
