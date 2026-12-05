# NovaTech Store — Full-Stack E-Commerce Platform

A complete full-stack e-commerce web application built around the original Python order processing system (`ecommerce.py`), upgraded with a Flask REST API, SQLite + SQLAlchemy persistence, JWT authentication, role-based admin dashboard, and a responsive Bootstrap 5 storefront.

> **Original Code Backup:** `ecommerce.py` is preserved intact, and an untouched backup is saved at `ecommerce_original_backup.py`.

---

## Project Structure

```text
project/
├── ecommerce.py                  # Preserved original Python order processing script
├── ecommerce_original_backup.py  # Untouched backup copy of original script
├── requirements.txt              # Python dependencies
├── README.md                     # Complete setup & testing documentation
├── backend/
│   ├── __init__.py
│   ├── app.py                    # Flask application factory, CORS & static frontend server
│   ├── config.py                 # Environment, SQLite & JWT configuration
│   ├── models.py                 # SQLAlchemy models (User, Category, Product, Address, Order, OrderItem, Payment)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db.py                 # SQLAlchemy instance
│   │   ├── seed.py               # Initial sample categories, products, users & orders
│   │   └── ecommerce.db          # Persistent SQLite database (auto-created on first run)
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py               # Register, login, profile & saved addresses API
│   │   ├── products.py           # Catalog, search, filters, sorting & product details API
│   │   ├── orders.py             # Cart pricing preview, checkout & customer order history API
│   │   └── admin.py              # Protected admin CRUD, inventory, order status & reports API
│   └── services/
│       ├── __init__.py
│       ├── order_engine.py       # Preserves & integrates all 10 functions from ecommerce.py
│       ├── auth_service.py       # PBKDF2 password hashing, JWT tokens & role guards
│       └── payment_service.py    # Cash on Delivery & Simulated Test Payment gateway adapter
├── frontend/
│   ├── index.html                # Home page (hero, categories, featured, offers, trending, new arrivals)
│   ├── shop.html                 # Shop catalog with search, category, price, availability & sorting
│   ├── product.html              # Product details with image gallery, quantity selector & related items
│   ├── cart.html                 # Persistent cart with backend-calculated subtotal, discount & shipping
│   ├── checkout.html             # Checkout with address, COD & Simulated Test Payment selection
│   ├── login.html                # User sign-in with quick test-account buttons
│   ├── register.html             # Customer registration
│   ├── profile.html              # Profile editing, password update & saved addresses
│   ├── orders.html               # Customer order history & payment/order status
│   ├── admin/
│   │   └── index.html            # Secure Admin Dashboard (KPIs, inventory, products, categories, orders, reports)
│   ├── css/
│   │   └── styles.css            # Custom modern storefront & admin styling
│   ├── js/
│   │   ├── api.js                # API client, auth session helpers & shared navbar/footer
│   │   ├── cart.js               # Cart persistence & live backend pricing preview
│   │   ├── auth.js               # Login, register & profile controllers
│   │   ├── storefront.js         # Home & Shop page controllers
│   │   ├── product.js            # Product details & gallery controller
│   │   ├── checkout.js           # Cart & Checkout flow controller
│   │   ├── orders.js             # Order history controller
│   │   └── admin.js              # Admin dashboard controller
│   └── images/                   # Local studio product photography & vector assets
└── tests/
    └── test_ecommerce.py         # Automated pytest suite for business logic, APIs, auth & inventory
```

---

## Preserved Business Rules (`backend/services/order_engine.py`)

All 10 original functions (`calculate_total`, `calculate_order_subtotal`, `calculate_discount`, `calculate_shipping`, `validate_order`, `process_order`, `process_all_orders`, `generate_customer_report`, `generate_product_report`, `generate_sales_report`) are preserved and integrated into the Flask checkout and admin reporting pipeline:

- **Tiered Discounts:** `15%` for subtotal >= `$1000`, `10%` for >= `$500`, `5%` for >= `$200`, otherwise `0%`.
- **Shipping:** Free (`$0`) for subtotal >= `$500`, otherwise `$20`.
- **Validation:** Validates customer, order ID, payment status, non-empty items, existing products, positive integer quantities (rejecting booleans), and accumulates duplicate product quantities before checking stock.
- **Inventory Protection:** Deducts stock **only** when an order is confirmed as `paid`. Pending (COD) orders do not deduct stock, and negative inventory is never permitted.

---

## Installation & Running

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```
*(If running in an environment where Windows Application Control blocks SQLAlchemy Cython extensions, install SQLAlchemy with `$env:DISABLE_SQLALCHEMY_CEXT="1"; python -m pip install --no-binary sqlalchemy "sqlalchemy>=2.0.25,<2.1"`.)*

### 2. Start the Backend Server
From the project root (`C:\Users\LAPTOP ARENA\Desktop\project`):
```bash
python backend/app.py
```
The server starts on **`http://127.0.0.1:5000`**, automatically initializes `backend/database/ecommerce.db`, and seeds initial categories, products, users, and sample orders on the first run.

### 3. Open the Frontend
Open **`http://127.0.0.1:5000/`** in your browser (Flask serves both the `/api/*` endpoints and the `frontend/` pages).
*(You may also serve `frontend/` separately via Live Server; `frontend/js/api.js` automatically targets `http://127.0.0.1:5000/api`.)*

---

## Test Accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| **Admin** | `admin@novatech.shop` | `Admin@123` |
| **Customer (Ali)** | `ali@example.com` | `Customer@123` |
| **Customer (Ahmed)** | `ahmed@example.com` | `Customer@123` |

You can also register a brand-new customer account at `/register.html`.

---

## Running Automated Tests
```bash
python -m pytest -v
```
