from flask import Blueprint, jsonify, request

from backend.database.db import db
from backend.models import Address, User
from backend.services.auth_service import (
    generate_token,
    get_current_user,
    hash_password,
    login_required,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()

    if not name or len(name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please provide a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        phone=phone,
        role="customer",
    )
    db.session.add(user)
    db.session.commit()

    token = generate_token(user)
    return jsonify(
        {
            "message": "Registration successful.",
            "token": token,
            "user": user.to_dict(),
        }
    ), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not verify_password(user.password_hash, password):
        return jsonify({"error": "Invalid email or password."}), 401

    if not user.is_active:
        return jsonify({"error": "Account is deactivated. Contact support."}), 403

    token = generate_token(user)
    return jsonify(
        {
            "message": "Login successful.",
            "token": token,
            "user": user.to_dict(),
        }
    )


@auth_bp.post("/logout")
def logout():
    # JWT is stateless; frontend clears stored token. Endpoint provided for client consistency.
    return jsonify({"message": "Logged out successfully."})


@auth_bp.get("/me")
@login_required
def get_profile():
    user = get_current_user()
    addresses = [a.to_dict() for a in user.addresses.order_by(Address.is_default.desc()).all()]
    return jsonify({"user": user.to_dict(), "addresses": addresses})


@auth_bp.put("/me")
@login_required
def update_profile():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()

    if name:
        if len(name) < 2:
            return jsonify({"error": "Name must be at least 2 characters."}), 400
        user.name = name

    if "phone" in data:
        user.phone = phone

    new_password = data.get("new_password")
    current_password = data.get("current_password")
    if new_password:
        if not current_password or not verify_password(user.password_hash, current_password):
            return jsonify({"error": "Current password is incorrect."}), 400
        if len(new_password) < 6:
            return jsonify({"error": "New password must be at least 6 characters."}), 400
        user.password_hash = hash_password(new_password)

    db.session.commit()
    return jsonify({"message": "Profile updated successfully.", "user": user.to_dict()})


@auth_bp.post("/addresses")
@login_required
def add_address():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    full_name = (data.get("full_name") or user.name).strip()
    phone = (data.get("phone") or user.phone or "").strip()
    street = (data.get("street_address") or "").strip()
    city = (data.get("city") or "").strip()
    state = (data.get("state") or "").strip()
    postal_code = (data.get("postal_code") or "").strip()
    country = (data.get("country") or "United States").strip()
    is_default = bool(data.get("is_default", False))

    if not street or not city or not phone:
        return jsonify({"error": "Phone, street address, and city are required."}), 400

    if is_default or user.addresses.count() == 0:
        Address.query.filter_by(user_id=user.id).update({"is_default": False})
        is_default = True

    address = Address(
        user_id=user.id,
        full_name=full_name,
        phone=phone,
        street_address=street,
        city=city,
        state=state,
        postal_code=postal_code,
        country=country,
        is_default=is_default,
    )
    db.session.add(address)
    db.session.commit()
    return jsonify({"message": "Address saved.", "address": address.to_dict()}), 201


@auth_bp.delete("/addresses/<int:address_id>")
@login_required
def delete_address(address_id: int):
    user = get_current_user()
    address = Address.query.filter_by(id=address_id, user_id=user.id).first()
    if not address:
        return jsonify({"error": "Address not found."}), 404
    db.session.delete(address)
    db.session.commit()
    return jsonify({"message": "Address removed."})
