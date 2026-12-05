from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from backend.database.db import db
from backend.models import Category, Product

products_bp = Blueprint("products", __name__, url_prefix="/api")


@products_bp.get("/categories")
def list_categories():
    categories = Category.query.order_by(Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in categories]})


@products_bp.get("/products")
def list_products():
    """
    List active products with search, category, price range, availability,
    section flags (featured, trending, new_arrival, special_offer), and sorting.
    """
    query = Product.query.filter_by(is_active=True)

    search = (request.args.get("search") or request.args.get("q") or "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.sku.ilike(pattern),
            )
        )

    category_param = (request.args.get("category") or "").strip()
    if category_param and category_param.lower() != "all":
        if category_param.isdigit():
            query = query.filter(Product.category_id == int(category_param))
        else:
            cat = Category.query.filter(
                or_(
                    Category.slug.ilike(category_param),
                    Category.name.ilike(category_param),
                )
            ).first()
            if cat:
                query = query.filter(Product.category_id == cat.id)
            else:
                return jsonify({"products": [], "total": 0})

    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")
    if min_price is not None and min_price != "":
        try:
            query = query.filter(Product.price >= float(min_price))
        except ValueError:
            return jsonify({"error": "Invalid min_price filter."}), 400
    if max_price is not None and max_price != "":
        try:
            query = query.filter(Product.price <= float(max_price))
        except ValueError:
            return jsonify({"error": "Invalid max_price filter."}), 400

    in_stock_only = (request.args.get("in_stock") or "").lower() in ("1", "true", "yes")
    if in_stock_only:
        query = query.filter(Product.stock > 0)

    section = (request.args.get("section") or "").strip().lower()
    if section == "featured":
        query = query.filter(Product.is_featured.is_(True))
    elif section == "trending":
        query = query.filter(Product.is_trending.is_(True))
    elif section in ("new", "new_arrival", "new_arrivals"):
        query = query.filter(Product.is_new_arrival.is_(True))
    elif section in ("offer", "offers", "special_offer", "special_offers"):
        query = query.filter(Product.is_special_offer.is_(True))

    sort = (request.args.get("sort") or "popularity").strip().lower()
    if sort == "price_asc":
        query = query.order_by(Product.price.asc(), Product.id.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc(), Product.id.asc())
    elif sort == "newest":
        query = query.order_by(Product.created_at.desc(), Product.id.desc())
    elif sort == "name_asc":
        query = query.order_by(Product.name.asc())
    else:  # popularity
        query = query.order_by(Product.popularity.desc(), Product.id.asc())

    limit = request.args.get("limit", type=int)
    if limit and limit > 0:
        products = query.limit(limit).all()
    else:
        products = query.all()

    return jsonify({"products": [p.to_dict() for p in products], "total": len(products)})


@products_bp.get("/products/search")
def search_products():
    """Dedicated search alias returning matching active products."""
    return list_products()


@products_bp.get("/products/<product_ref>")
def get_product_details(product_ref: str):
    """Fetch a single product by numeric ID, SKU (e.g., P001), or slug, plus related products."""
    product = None
    if product_ref.isdigit():
        product = db.session.get(Product, int(product_ref))
    if not product:
        product = Product.query.filter(
            or_(Product.sku.ilike(product_ref), Product.slug == product_ref)
        ).first()

    if not product or not product.is_active:
        return jsonify({"error": "Product not found."}), 404

    related = (
        Product.query.filter(
            Product.is_active.is_(True),
            Product.category_id == product.category_id,
            Product.id != product.id,
        )
        .order_by(Product.popularity.desc())
        .limit(4)
        .all()
    )

    if len(related) < 4:
        existing_ids = {product.id, *[r.id for r in related]}
        extra = (
            Product.query.filter(
                Product.is_active.is_(True),
                ~Product.id.in_(existing_ids),
            )
            .order_by(Product.popularity.desc())
            .limit(4 - len(related))
            .all()
        )
        related.extend(extra)

    return jsonify(
        {
            "product": product.to_dict(),
            "related_products": [r.to_dict() for r in related],
        }
    )
