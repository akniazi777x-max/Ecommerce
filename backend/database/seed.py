import json

from backend.database.db import db
from backend.models import Address, Category, Order, Product, User
from backend.services.auth_service import hash_password
from backend.services.order_engine import create_and_process_db_order


def seed_database():
    """Initialize sample categories, users, products, and initial orders if DB is empty."""
    if User.query.first() is not None or Product.query.first() is not None:
        return

    # 1. Users (Admin + Sample Customers matching ecommerce.py)
    admin = User(
        name="Store Admin",
        email="admin@novatech.shop",
        password_hash=hash_password("Admin@123"),
        phone="+1-555-0100",
        role="admin",
    )
    ali = User(
        name="Ali",
        email="ali@example.com",
        password_hash=hash_password("Customer@123"),
        phone="+1-555-0142",
        role="customer",
    )
    ahmed = User(
        name="Ahmed",
        email="ahmed@example.com",
        password_hash=hash_password("Customer@123"),
        phone="+1-555-0198",
        role="customer",
    )
    db.session.add_all([admin, ali, ahmed])
    db.session.flush()

    ali_addr = Address(
        user_id=ali.id,
        full_name="Ali",
        phone="+1-555-0142",
        street_address="742 Evergreen Tech Park",
        city="Austin",
        state="TX",
        postal_code="78701",
        country="United States",
        is_default=True,
    )
    ahmed_addr = Address(
        user_id=ahmed.id,
        full_name="Ahmed",
        phone="+1-555-0198",
        street_address="210 Market Innovation Blvd",
        city="Seattle",
        state="WA",
        postal_code="98101",
        country="United States",
        is_default=True,
    )
    db.session.add_all([ali_addr, ahmed_addr])
    db.session.flush()

    # 2. Categories
    categories_data = [
        {
            "name": "Electronics",
            "slug": "electronics",
            "description": "Flagship laptops, ultra-sharp displays, and creator workstations.",
            "icon": "fa-laptop",
            "image_url": "/images/laptop.jpg",
        },
        {
            "name": "Accessories",
            "slug": "accessories",
            "description": "Precision mice, mechanical keyboards, high-speed hubs, and storage.",
            "icon": "fa-keyboard",
            "image_url": "/images/keyboard.jpg",
        },
        {
            "name": "Audio",
            "slug": "audio",
            "description": "Studio-grade wireless headphones and acoustic soundbars.",
            "icon": "fa-headphones",
            "image_url": "/images/headphones.jpg",
        },
        {
            "name": "Wearables",
            "slug": "wearables",
            "description": "Connected smartwatches and everyday fitness hardware.",
            "icon": "fa-clock",
            "image_url": "/images/smartwatch.jpg",
        },
        {
            "name": "Smart Home",
            "slug": "smart-home",
            "description": "Intelligent lighting, mesh networking, and modern workspace gear.",
            "icon": "fa-house-signal",
            "image_url": "/images/smart-lamp.jpg",
        },
    ]

    cat_map: dict[str, Category] = {}
    for c in categories_data:
        cat = Category(**c)
        db.session.add(cat)
        cat_map[c["name"]] = cat
    db.session.flush()

    # 3. Products (P001-P004 match ecommerce.py exact initial prices & stock)
    products_data = [
        {
            "sku": "P001",
            "name": "Laptop",
            "slug": "pro-ultrabook-laptop",
            "description": (
                "CNC-milled aluminum 15-inch flagship ultrabook powered by a 12-core processor, "
                "32GB unified memory, 1TB NVMe storage, and an anti-reflective OLED studio display."
            ),
            "price": 1200.0,
            "original_price": 1399.0,
            "stock": 10,
            "category": "Electronics",
            "image_url": "/images/laptop.jpg",
            "gallery": ["/images/laptop.jpg", "/images/hero-banner.jpg", "/images/monitor.jpg"],
            "is_featured": True,
            "is_trending": True,
            "is_new_arrival": False,
            "is_special_offer": True,
            "popularity": 96,
            "rating": 4.9,
            "review_count": 128,
        },
        {
            "sku": "P002",
            "name": "Mouse",
            "slug": "precision-wireless-mouse",
            "description": (
                "Ergonomic wireless performance mouse with a 26,000 DPI optical sensor, "
                "MagSpeed electromagnetic scroll wheel, and 70-day USB-C battery life."
            ),
            "price": 25.0,
            "original_price": 35.0,
            "stock": 50,
            "category": "Accessories",
            "image_url": "/images/mouse.jpg",
            "gallery": ["/images/mouse.jpg", "/images/keyboard.jpg", "/images/hero-banner.jpg"],
            "is_featured": True,
            "is_trending": True,
            "is_new_arrival": False,
            "is_special_offer": True,
            "popularity": 94,
            "rating": 4.8,
            "review_count": 214,
        },
        {
            "sku": "P003",
            "name": "Keyboard",
            "slug": "tactile-mechanical-keyboard",
            "description": (
                "Compact 75% wireless mechanical keyboard featuring gasket-mounted acoustic foam, "
                "hot-swappable tactile switches, and double-shot PBT keycaps."
            ),
            "price": 75.0,
            "original_price": 95.0,
            "stock": 20,
            "category": "Accessories",
            "image_url": "/images/keyboard.jpg",
            "gallery": ["/images/keyboard.jpg", "/images/mouse.jpg", "/images/hero-banner.jpg"],
            "is_featured": True,
            "is_trending": True,
            "is_new_arrival": True,
            "is_special_offer": True,
            "popularity": 89,
            "rating": 4.8,
            "review_count": 87,
        },
        {
            "sku": "P004",
            "name": "Monitor",
            "slug": "4k-frameless-studio-monitor",
            "description": (
                "27-inch 4K UHD IPS Black display with 99% DCI-P3 color accuracy, "
                "single-cable 90W USB-C power delivery, and height-adjustable aluminum stand."
            ),
            "price": 300.0,
            "original_price": 360.0,
            "stock": 15,
            "category": "Electronics",
            "image_url": "/images/monitor.jpg",
            "gallery": ["/images/monitor.jpg", "/images/laptop.jpg", "/images/hero-banner.jpg"],
            "is_featured": True,
            "is_trending": False,
            "is_new_arrival": False,
            "is_special_offer": True,
            "popularity": 84,
            "rating": 4.7,
            "review_count": 64,
        },
        {
            "sku": "P005",
            "name": "Studio ANC Headphones",
            "slug": "studio-anc-headphones",
            "description": (
                "Reference-grade wireless headphones with hybrid active noise cancellation, "
                "40mm beryllium drivers, and 45-hour lossless USB-C & Bluetooth playback."
            ),
            "price": 249.0,
            "original_price": 299.0,
            "stock": 4,
            "category": "Audio",
            "image_url": "/images/headphones.jpg",
            "gallery": ["/images/headphones.jpg", "/images/soundbar.svg", "/images/hero-banner.jpg"],
            "is_featured": True,
            "is_trending": True,
            "is_new_arrival": True,
            "is_special_offer": True,
            "popularity": 92,
            "rating": 4.9,
            "review_count": 156,
        },
        {
            "sku": "P006",
            "name": "Apex Smartwatch Pro",
            "slug": "apex-smartwatch-pro",
            "description": (
                "Sapphire-crystal AMOLED smartwatch with dual-frequency GPS, "
                "continuous heart-rate & SpO2 sensors, and 10-day titanium battery life."
            ),
            "price": 329.0,
            "original_price": None,
            "stock": 18,
            "category": "Wearables",
            "image_url": "/images/smartwatch.svg",
            "gallery": ["/images/smartwatch.svg", "/images/headphones.jpg"],
            "is_featured": True,
            "is_trending": True,
            "is_new_arrival": True,
            "is_special_offer": False,
            "popularity": 86,
            "rating": 4.7,
            "review_count": 73,
        },
        {
            "sku": "P007",
            "name": "7-in-1 Aluminum USB-C Hub",
            "slug": "aluminum-usbc-hub",
            "description": (
                "Pocket-sized anodized aluminum dock with 4K 60Hz HDMI, 100W PD pass-through, "
                "10Gbps USB-A/C ports, and UHS-II SD card reader."
            ),
            "price": 59.0,
            "original_price": 79.0,
            "stock": 3,
            "category": "Accessories",
            "image_url": "/images/usbc-hub.jpg",
            "gallery": ["/images/usbc-hub.jpg", "/images/laptop.jpg"],
            "is_featured": False,
            "is_trending": True,
            "is_new_arrival": False,
            "is_special_offer": True,
            "popularity": 78,
            "rating": 4.6,
            "review_count": 49,
        },
        {
            "sku": "P008",
            "name": "4K HDR Creator Webcam",
            "slug": "4k-hdr-creator-webcam",
            "description": (
                "Large Sony STARVIS sensor webcam delivering crisp 4K 30fps video, "
                "AI auto-framing, dual beamforming mics, and magnetic privacy shutter."
            ),
            "price": 149.0,
            "original_price": None,
            "stock": 12,
            "category": "Electronics",
            "image_url": "/images/webcam.svg",
            "gallery": ["/images/webcam.svg", "/images/monitor.jpg"],
            "is_featured": False,
            "is_trending": False,
            "is_new_arrival": True,
            "is_special_offer": False,
            "popularity": 71,
            "rating": 4.6,
            "review_count": 38,
        },
        {
            "sku": "P009",
            "name": "Hi-Fi Desktop Soundbar",
            "slug": "hifi-desktop-soundbar",
            "description": (
                "Compact acoustic soundbar engineered for desks with dual passive radiators, "
                "spatial audio DSP, USB-C audio, and Bluetooth 5.3."
            ),
            "price": 189.0,
            "original_price": 229.0,
            "stock": 9,
            "category": "Audio",
            "image_url": "/images/soundbar.svg",
            "gallery": ["/images/soundbar.svg", "/images/headphones.jpg"],
            "is_featured": False,
            "is_trending": True,
            "is_new_arrival": True,
            "is_special_offer": True,
            "popularity": 75,
            "rating": 4.7,
            "review_count": 42,
        },
        {
            "sku": "P010",
            "name": "Smart Ambient Desk Lamp",
            "slug": "smart-ambient-desk-lamp",
            "description": (
                "Stepless dimming architectural LED desk lamp with circadian color tuning "
                "(2700K-6500K), wireless Qi2 charging base, and app control."
            ),
            "price": 89.0,
            "original_price": None,
            "stock": 22,
            "category": "Smart Home",
            "image_url": "/images/smart-lamp.svg",
            "gallery": ["/images/smart-lamp.svg", "/images/hero-banner.jpg"],
            "is_featured": False,
            "is_trending": False,
            "is_new_arrival": True,
            "is_special_offer": False,
            "popularity": 68,
            "rating": 4.8,
            "review_count": 51,
        },
        {
            "sku": "P011",
            "name": "Thunderbolt NVMe SSD 2TB",
            "slug": "thunderbolt-nvme-ssd-2tb",
            "description": (
                "Rugged IP65 pocket SSD hitting 3,200 MB/s read speeds over USB4/Thunderbolt, "
                "built for 4K/8K video editing and instant backups."
            ),
            "price": 219.0,
            "original_price": 259.0,
            "stock": 5,
            "category": "Accessories",
            "image_url": "/images/ssd.svg",
            "gallery": ["/images/ssd.svg", "/images/usbc-hub.jpg"],
            "is_featured": False,
            "is_trending": True,
            "is_new_arrival": False,
            "is_special_offer": True,
            "popularity": 82,
            "rating": 4.9,
            "review_count": 94,
        },
        {
            "sku": "P012",
            "name": "Mesh Wi-Fi 6E Smart Hub",
            "slug": "mesh-wifi-6e-smart-hub",
            "description": (
                "Tri-band Wi-Fi 6E router & smart home Matter bridge covering up to 3,000 sq ft "
                "with 2.5Gbps WAN/LAN ports."
            ),
            "price": 279.0,
            "original_price": None,
            "stock": 11,
            "category": "Smart Home",
            "image_url": "/images/wifi-hub.svg",
            "gallery": ["/images/wifi-hub.svg", "/images/smart-lamp.svg"],
            "is_featured": False,
            "is_trending": False,
            "is_new_arrival": True,
            "is_special_offer": False,
            "popularity": 65,
            "rating": 4.6,
            "review_count": 29,
        },
    ]

    for p in products_data:
        cat = cat_map[p["category"]]
        prod = Product(
            sku=p["sku"],
            name=p["name"],
            slug=p["slug"],
            description=p["description"],
            price=p["price"],
            original_price=p["original_price"],
            stock=p["stock"],
            category_id=cat.id,
            image_url=p["image_url"],
            gallery_json=json.dumps(p["gallery"]),
            is_featured=p["is_featured"],
            is_trending=p["is_trending"],
            is_new_arrival=p["is_new_arrival"],
            is_special_offer=p["is_special_offer"],
            popularity=p["popularity"],
            rating=p["rating"],
            review_count=p["review_count"],
            is_active=True,
        )
        db.session.add(prod)

    db.session.commit()

    # 4. Seed the 3 initial orders from ecommerce.py using the integrated order engine
    if Order.query.first() is None:
        create_and_process_db_order(
            customer_name="Ali",
            customer_email=ali.email,
            customer_phone=ali.phone,
            raw_items=[
                {"product_id": "P001", "quantity": 1},
                {"product_id": "P002", "quantity": 2},
            ],
            payment_method="test_card",
            payment_simulation="success",
            shipping_address=ali_addr.to_dict(),
            user_id=ali.id,
            address_id=ali_addr.id,
            explicit_order_code="ORD001",
            notes="Seeded from original ecommerce.py sample data",
        )
        create_and_process_db_order(
            customer_name="Ahmed",
            customer_email=ahmed.email,
            customer_phone=ahmed.phone,
            raw_items=[
                {"product_id": "P003", "quantity": 2},
                {"product_id": "P004", "quantity": 1},
            ],
            payment_method="test_card",
            payment_simulation="success",
            shipping_address=ahmed_addr.to_dict(),
            user_id=ahmed.id,
            address_id=ahmed_addr.id,
            explicit_order_code="ORD002",
            notes="Seeded from original ecommerce.py sample data",
        )
        create_and_process_db_order(
            customer_name="Ali",
            customer_email=ali.email,
            customer_phone=ali.phone,
            raw_items=[{"product_id": "P002", "quantity": 5}],
            payment_method="cod",
            shipping_address=ali_addr.to_dict(),
            user_id=ali.id,
            address_id=ali_addr.id,
            explicit_order_code="ORD003",
            notes="Pending COD order seeded from ecommerce.py",
        )
