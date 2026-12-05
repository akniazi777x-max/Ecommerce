from copy import deepcopy
from decimal import Decimal, InvalidOperation
import math


# -----------------------------
# 1. CONSTANTS
# -----------------------------

DISCOUNT_15 = Decimal("0.15")
DISCOUNT_10 = Decimal("0.10")
DISCOUNT_5 = Decimal("0.05")

FREE_SHIPPING_LIMIT = Decimal("500")
SHIPPING_CHARGES = Decimal("20")

LOW_STOCK_LIMIT = 5

VALID_OPTIONS = {"include_shipping", "apply_discount"}


# -----------------------------
# 2. PRODUCTS
# -----------------------------

products = {
    "P001": {"name": "Laptop", "price": 1200, "category": "Electronics", "stock": 10},
    "P002": {"name": "Mouse", "price": 25, "category": "Accessories", "stock": 50},
    "P003": {"name": "Keyboard", "price": 75, "category": "Accessories", "stock": 20},
    "P004": {"name": "Monitor", "price": 300, "category": "Electronics", "stock": 15}
}

# Original inventory is saved so main() can be run again.
initial_products = deepcopy(products)


# -----------------------------
# 3. ORDERS
# -----------------------------

orders = [
    {
        "order_id": "ORD001",
        "customer": "Ali",
        "items": [
            {"product_id": "P001", "quantity": 1},
            {"product_id": "P002", "quantity": 2}
        ],
        "payment_status": "paid"
    },
    {
        "order_id": "ORD002",
        "customer": "Ahmed",
        "items": [
            {"product_id": "P003", "quantity": 2},
            {"product_id": "P004", "quantity": 1}
        ],
        "payment_status": "paid"
    },
    {
        "order_id": "ORD003",
        "customer": "Ali",
        "items": [
            {"product_id": "P002", "quantity": 5}
        ],
        "payment_status": "pending"
    }
]


# Tracks successfully processed paid order IDs.
processed_order_ids = set()


# -----------------------------
# 4. MONEY HELPER
# -----------------------------

def to_decimal(value):
    """Safely convert a valid number into Decimal."""

    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid price")

    if not isinstance(value, (int, float, Decimal)):
        raise ValueError("Price must be numeric")

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Price must be finite")

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid price")

    if not result.is_finite():
        raise ValueError("Price must be finite")

    return result


# -----------------------------
# 5. HELPER FUNCTION (*args)
# -----------------------------

def calculate_total(*values):
    """Accepts multiple values and returns their sum."""

    total = Decimal("0")

    for value in values:
        total += to_decimal(value)

    return total


# -----------------------------
# 6. VALIDATE PRODUCT CATALOG
# -----------------------------

def validate_catalog(products):

    if not isinstance(products, dict) or not products:
        return False, "Product inventory is empty or invalid"

    for product_id, product in products.items():

        if not isinstance(product_id, str) or not product_id.strip():
            return False, "Invalid product ID in inventory"

        if not isinstance(product, dict):
            return False, f"Invalid product data for {product_id}"

        name = product.get("name")
        category = product.get("category")
        price = product.get("price")
        stock = product.get("stock")

        if not isinstance(name, str) or not name.strip():
            return False, f"Invalid product name for {product_id}"

        if not isinstance(category, str) or not category.strip():
            return False, f"Invalid category for {product_id}"

        try:
            price = to_decimal(price)
        except ValueError:
            return False, f"Invalid price for {product_id}"

        if price < 0:
            return False, f"Negative price for {product_id}"

        if isinstance(stock, bool) or not isinstance(stock, int):
            return False, f"Stock must be an integer for {product_id}"

        if stock < 0:
            return False, f"Stock cannot be negative for {product_id}"

    return True, "Product catalog is valid"


# -----------------------------
# 7. CALCULATE SUBTOTAL
# -----------------------------

def calculate_order_subtotal(order, products):

    subtotal = Decimal("0")

    for item in order["items"]:

        product_id = item["product_id"]
        quantity = item["quantity"]

        price = to_decimal(products[product_id]["price"])

        subtotal += price * quantity

    return subtotal


# -----------------------------
# 8. CALCULATE DISCOUNT
# -----------------------------

def calculate_discount(subtotal):

    subtotal = to_decimal(subtotal)

    if subtotal >= 1000:
        return subtotal * DISCOUNT_15

    elif subtotal >= 500:
        return subtotal * DISCOUNT_10

    elif subtotal >= 200:
        return subtotal * DISCOUNT_5

    return Decimal("0")


# -----------------------------
# 9. CALCULATE SHIPPING
# -----------------------------

def calculate_shipping(subtotal):

    subtotal = to_decimal(subtotal)

    if subtotal >= FREE_SHIPPING_LIMIT:
        return Decimal("0")

    return SHIPPING_CHARGES


# -----------------------------
# 10. VALIDATE ORDER
# -----------------------------

def validate_order(order, products):

    # Validate product catalog first
    catalog_valid, catalog_message = validate_catalog(products)

    if not catalog_valid:
        return False, catalog_message

    # Order must be a dictionary
    if not isinstance(order, dict):
        return False, "Invalid order format"

    # Customer validation
    customer = order.get("customer")

    if not isinstance(customer, str) or not customer.strip():
        return False, "Customer name is missing or invalid"

    # Order ID validation
    order_id = order.get("order_id")

    if not isinstance(order_id, str) or not order_id.strip():
        return False, "Order ID is missing or invalid"

    # Payment status validation
    payment_status = order.get("payment_status")

    if payment_status not in ("paid", "pending"):
        return False, "Invalid payment status"

    # Items validation
    items = order.get("items")

    if not isinstance(items, list) or not items:
        return False, "Order has no items"

    # Track repeated product quantities
    requested_stock = {}

    for item in items:

        if not isinstance(item, dict):
            return False, "Invalid item format"

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        # Product ID must be a string
        if not isinstance(product_id, str):
            return False, "Product ID must be a string"

        if product_id not in products:
            return False, f"Unknown product ID: {product_id}"

        # Quantity must be a positive integer, not bool
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return False, "Quantity must be an integer"

        if quantity <= 0:
            return False, "Quantity must be greater than zero"

        requested_stock[product_id] = (
            requested_stock.get(product_id, 0) + quantity
        )

    # Check stock after combining repeated products
    for product_id, quantity in requested_stock.items():

        available_stock = products[product_id]["stock"]

        if quantity > available_stock:
            return False, (
                f"Insufficient stock for {products[product_id]['name']}. "
                f"Available: {available_stock}, Requested: {quantity}"
            )

    return True, "Order is valid"


# -----------------------------
# 11. VALIDATE OPTIONS (**kwargs)
# -----------------------------

def validate_options(options):

    # Reject unknown options
    unknown_options = set(options) - VALID_OPTIONS

    if unknown_options:
        return False, (
            "Unknown option(s): " + ", ".join(sorted(unknown_options))
        )

    # Options must be actual booleans
    for option_name, option_value in options.items():

        if not isinstance(option_value, bool):
            return False, f"{option_name} must be True or False"

    return True, "Options are valid"


# -----------------------------
# 12. REJECTED ORDER RESULT
# -----------------------------

def rejected_order_result(order, reason):

    order_id = "Unknown"
    customer = "Unknown"

    if isinstance(order, dict):

        possible_id = order.get("order_id")
        possible_customer = order.get("customer")

        if isinstance(possible_id, str):
            order_id = possible_id

        if isinstance(possible_customer, str):
            customer = possible_customer

    return {
        "order_id": order_id,
        "customer": customer,
        "status": "rejected",
        "reason": reason,
        "subtotal": Decimal("0"),
        "discount": Decimal("0"),
        "shipping": Decimal("0"),
        "total": Decimal("0"),
        "items": []
    }


# -----------------------------
# 13. PROCESS SINGLE ORDER
# -----------------------------

def process_order(order, products, **options):

    # Validate options
    options_valid, options_message = validate_options(options)

    if not options_valid:
        return rejected_order_result(order, options_message)

    include_shipping = options.get("include_shipping", True)
    apply_discount = options.get("apply_discount", True)

    # Check duplicate paid order ID before processing again
    if isinstance(order, dict):

        order_id = order.get("order_id")

        if (
            isinstance(order_id, str)
            and order_id in processed_order_ids
        ):
            return rejected_order_result(
                order,
                f"Duplicate order ID: {order_id}"
            )

    # Validate order
    is_valid, message = validate_order(order, products)

    if not is_valid:
        return rejected_order_result(order, message)

    # Calculate subtotal
    subtotal = calculate_order_subtotal(order, products)

    # Calculate discount
    if apply_discount:
        discount = calculate_discount(subtotal)
    else:
        discount = Decimal("0")

    # Calculate shipping
    if include_shipping:
        shipping = calculate_shipping(subtotal)
    else:
        shipping = Decimal("0")

    # Calculate final total
    total = calculate_total(subtotal, -discount, shipping)

    payment_status = order["payment_status"]

    # Paid order
    if payment_status == "paid":

        # Deduct stock only after all validation succeeds
        for item in order["items"]:

            product_id = item["product_id"]
            quantity = item["quantity"]

            products[product_id]["stock"] -= quantity

        # Remember successfully processed paid order
        processed_order_ids.add(order["order_id"])

        status = "paid"

    # Pending order: no stock deduction
    else:
        status = "pending"

    # Copy items so the result does not share mutable dictionaries
    copied_items = deepcopy(order["items"])

    return {
        "order_id": order["order_id"],
        "customer": order["customer"],
        "status": status,
        "reason": "",
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
        "items": copied_items
    }


# -----------------------------
# 14. PROCESS ALL ORDERS
# -----------------------------

def process_all_orders(orders, products, **options):

    processed_orders = []

    if not isinstance(orders, (list, tuple)):
        orders = [orders]

    for order in orders:

        result = process_order(order, products, **options)

        processed_orders.append(result)

    return processed_orders


# -----------------------------
# 15. CUSTOMER REPORT
# -----------------------------

def generate_customer_report(processed_orders):

    customer_sales = {}

    for order in processed_orders:

        if order["status"] == "paid":

            customer = order["customer"]
            total = order["total"]

            customer_sales[customer] = (
                customer_sales.get(customer, Decimal("0")) + total
            )

    sorted_customers = sorted(
        customer_sales.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return customer_sales, sorted_customers


# -----------------------------
# 16. PRODUCT REPORT
# -----------------------------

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

    # Top-selling products (handles ties)
    if product_sales:

        max_quantity = max(product_sales.values())

        top_product_ids = [
            product_id
            for product_id, quantity in product_sales.items()
            if quantity == max_quantity
        ]

    else:
        top_product_ids = []

    # Low stock products
    low_stock_products = [
        product["name"]
        for product in products.values()
        if product["stock"] <= LOW_STOCK_LIMIT
    ]

    # Unique categories
    categories = {
        product["category"]
        for product in products.values()
    }

    # Sort products by units sold
    sorted_products = sorted(
        product_sales.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return (
        product_sales,
        top_product_ids,
        low_stock_products,
        categories,
        sorted_products
    )


# -----------------------------
# 17. COMPLETE SALES REPORT
# -----------------------------

def generate_sales_report(processed_orders, products):

    total_orders = len(processed_orders)

    paid_orders = [
        order for order in processed_orders
        if order["status"] == "paid"
    ]

    pending_orders = [
        order for order in processed_orders
        if order["status"] == "pending"
    ]

    rejected_orders = [
        order for order in processed_orders
        if order["status"] == "rejected"
    ]

    # Only paid orders contribute to revenue
    total_revenue = sum(
        (order["total"] for order in paid_orders),
        Decimal("0")
    )

    total_discount = sum(
        (order["discount"] for order in paid_orders),
        Decimal("0")
    )

    total_shipping = sum(
        (order["shipping"] for order in paid_orders),
        Decimal("0")
    )

    # Customer report
    customer_sales, sorted_customers = generate_customer_report(
        processed_orders
    )

    # Product report
    (
        product_sales,
        top_product_ids,
        low_stock_products,
        categories,
        sorted_products
    ) = generate_product_report(processed_orders, products)

    # Top customer
    if sorted_customers:
        top_customer = sorted_customers[0][0]
    else:
        top_customer = "None"

    # Top-selling product names
    if top_product_ids:

        top_products = [
            products[product_id]["name"]
            for product_id in top_product_ids
        ]

        top_product = ", ".join(top_products)

    else:
        top_product = "None"

    # Display report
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

    print("\nLow Stock Products:")

    if low_stock_products:
        for product_name in low_stock_products:
            print(f"- {product_name}")
    else:
        print("- None")

    # Customer details
    print("\nCustomer Sales:")

    if customer_sales:
        for customer, amount in sorted_customers:
            print(f"- {customer}: ${amount:.2f}")
    else:
        print("- None")

    # Product details
    print("\nProduct Sales:")

    if sorted_products:
        for product_id, quantity in sorted_products:

            product_name = products[product_id]["name"]

            print(f"- {product_name}: {quantity} units")

    else:
        print("- None")

    # Categories
    print("\nProduct Categories:")

    if categories:
        for category in sorted(categories):
            print(f"- {category}")
    else:
        print("- None")

    print("================================\n")


# -----------------------------
# 18. MAIN PROGRAM
# -----------------------------

def main():

    global products

    # Reset inventory and duplicate tracking
    products = deepcopy(initial_products)
    processed_order_ids.clear()

    print("E-Commerce Order Processing System")
    print("--------------------------------")

    # Process all orders
    processed_orders = process_all_orders(
        orders,
        products,
        include_shipping=True,
        apply_discount=True
    )

    # Display individual order results
    print("\nORDER PROCESSING DETAILS")

    for order in processed_orders:

        print(f"\nOrder ID: {order['order_id']}")
        print(f"Customer: {order['customer']}")
        print(f"Status: {order['status']}")

        if order["status"] == "rejected":

            print(f"Reason: {order['reason']}")

        else:

            print(f"Subtotal: ${order['subtotal']:.2f}")
            print(f"Discount: ${order['discount']:.2f}")
            print(f"Shipping: ${order['shipping']:.2f}")
            print(f"Total: ${order['total']:.2f}")

    # Generate final sales report
    generate_sales_report(processed_orders, products)

    # Show remaining inventory
    print("REMAINING INVENTORY")

    for product_id, product in products.items():

        print(
            f"{product_id} - {product['name']} "
            f"| Stock: {product['stock']}"
        )


# -----------------------------
# RUN PROGRAM
# -----------------------------

if __name__ == "__main__":
    main()