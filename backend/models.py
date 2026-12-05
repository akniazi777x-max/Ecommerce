import json
from datetime import datetime, timezone

from backend.database.db import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(30), default="")
    role = db.Column(db.String(20), nullable=False, default="customer")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    orders = db.relationship("Order", back_populates="user", lazy="dynamic")
    addresses = db.relationship(
        "Address", back_populates="user", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone or "",
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default="")
    icon = db.Column(db.String(60), default="fa-box")
    image_url = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    products = db.relationship("Product", back_populates="category_rel", lazy="dynamic")

    def to_dict(self, include_count=True):
        data = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description or "",
            "icon": self.icon or "fa-box",
            "image_url": self.image_url or "",
        }
        if include_count:
            data["product_count"] = self.products.filter_by(is_active=True).count()
        return data


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(30), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float, nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True
    )
    image_url = db.Column(db.String(255), default="")
    gallery_json = db.Column(db.Text, default="[]")
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    is_trending = db.Column(db.Boolean, nullable=False, default=False)
    is_new_arrival = db.Column(db.Boolean, nullable=False, default=False)
    is_special_offer = db.Column(db.Boolean, nullable=False, default=False)
    popularity = db.Column(db.Integer, nullable=False, default=0)
    rating = db.Column(db.Float, nullable=False, default=4.7)
    review_count = db.Column(db.Integer, nullable=False, default=12)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    category_rel = db.relationship("Category", back_populates="products")
    order_items = db.relationship("OrderItem", back_populates="product")

    def get_gallery(self):
        try:
            items = json.loads(self.gallery_json or "[]")
            if isinstance(items, list) and items:
                return items
        except (ValueError, TypeError):
            pass
        return [self.image_url] if self.image_url else []

    def to_dict(self):
        category_name = self.category_rel.name if self.category_rel else "Uncategorized"
        discount_percent = 0
        if self.original_price and self.original_price > self.price:
            discount_percent = round(
                ((self.original_price - self.price) / self.original_price) * 100
            )
        return {
            "id": self.id,
            "sku": self.sku,
            "product_id": self.sku,
            "name": self.name,
            "slug": self.slug,
            "description": self.description or "",
            "price": round(float(self.price), 2),
            "original_price": (
                round(float(self.original_price), 2) if self.original_price else None
            ),
            "discount_percent": discount_percent,
            "stock": self.stock,
            "in_stock": self.stock > 0,
            "low_stock": 0 < self.stock <= 5,
            "category_id": self.category_id,
            "category": category_name,
            "image_url": self.image_url or "",
            "gallery": self.get_gallery(),
            "is_featured": self.is_featured,
            "is_trending": self.is_trending,
            "is_new_arrival": self.is_new_arrival,
            "is_special_offer": self.is_special_offer,
            "popularity": self.popularity,
            "rating": round(float(self.rating), 1),
            "review_count": self.review_count,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Address(db.Model):
    __tablename__ = "addresses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    street_address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), default="")
    postal_code = db.Column(db.String(30), default="")
    country = db.Column(db.String(100), nullable=False, default="United States")
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="addresses")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.full_name,
            "phone": self.phone,
            "street_address": self.street_address,
            "city": self.city,
            "state": self.state or "",
            "postal_code": self.postal_code or "",
            "country": self.country,
            "is_default": self.is_default,
        }


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    customer_name = db.Column(db.String(120), nullable=False)
    customer_email = db.Column(db.String(180), default="")
    customer_phone = db.Column(db.String(30), default="")
    address_id = db.Column(db.Integer, db.ForeignKey("addresses.id"), nullable=True)
    shipping_address_snapshot = db.Column(db.Text, default="{}")
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    discount = db.Column(db.Float, nullable=False, default=0.0)
    shipping = db.Column(db.Float, nullable=False, default=0.0)
    total = db.Column(db.Float, nullable=False, default=0.0)
    order_status = db.Column(db.String(30), nullable=False, default="pending")
    payment_status = db.Column(db.String(30), nullable=False, default="pending")
    stock_deducted = db.Column(db.Boolean, nullable=False, default=False)
    rejection_reason = db.Column(db.Text, default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user = db.relationship("User", back_populates="orders")
    address = db.relationship("Address")
    items = db.relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", back_populates="order", cascade="all, delete-orphan"
    )

    def get_shipping_address(self):
        try:
            return json.loads(self.shipping_address_snapshot or "{}")
        except (ValueError, TypeError):
            return {}

    def to_dict(self, include_items=True):
        latest_payment = self.payments[-1].to_dict() if self.payments else None
        data = {
            "id": self.id,
            "order_id": self.order_code,
            "order_code": self.order_code,
            "user_id": self.user_id,
            "customer": self.customer_name,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email or "",
            "customer_phone": self.customer_phone or "",
            "shipping_address": self.get_shipping_address(),
            "subtotal": round(float(self.subtotal), 2),
            "discount": round(float(self.discount), 2),
            "shipping": round(float(self.shipping), 2),
            "total": round(float(self.total), 2),
            "order_status": self.order_status,
            "payment_status": self.payment_status,
            "stock_deducted": self.stock_deducted,
            "rejection_reason": self.rejection_reason or "",
            "notes": self.notes or "",
            "payment": latest_payment,
            "item_count": sum(i.quantity for i in self.items),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False, index=True
    )
    product_sku = db.Column(db.String(30), nullable=False)
    product_name = db.Column(db.String(150), nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    line_total = db.Column(db.Float, nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product", back_populates="order_items")

    def to_dict(self):
        return {
            "id": self.id,
            "product_db_id": self.product_id,
            "product_id": self.product_sku,
            "sku": self.product_sku,
            "product_name": self.product_name,
            "image_url": self.product.image_url if self.product else "",
            "unit_price": round(float(self.unit_price), 2),
            "quantity": self.quantity,
            "line_total": round(float(self.line_total), 2),
        }


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True
    )
    payment_method = db.Column(db.String(50), nullable=False)
    provider = db.Column(db.String(50), nullable=False, default="internal")
    transaction_ref = db.Column(db.String(100), unique=True, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="USD")
    status = db.Column(db.String(30), nullable=False, default="pending")
    metadata_json = db.Column(db.Text, default="{}")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    order = db.relationship("Order", back_populates="payments")

    def to_dict(self):
        try:
            meta = json.loads(self.metadata_json or "{}")
        except (ValueError, TypeError):
            meta = {}
        return {
            "id": self.id,
            "order_id": self.order_id,
            "payment_method": self.payment_method,
            "provider": self.provider,
            "transaction_ref": self.transaction_ref,
            "amount": round(float(self.amount), 2),
            "currency": self.currency,
            "status": self.status,
            "metadata": meta,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
