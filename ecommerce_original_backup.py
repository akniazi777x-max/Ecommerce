


products = {
    "P001": {"name": "Laptop", "price": 1200, "category": "Electronics", "stock": 10},
    "P002": {"name": "Mouse", "price": 25, "category": "Accessories", "stock": 50},
    "P003": {"name": "Keyboard", "price": 75, "category": "Accessories", "stock": 20},
    "P004": {"name": "Monitor", "price": 300, "category": "Electronics", "stock": 15}
}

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



# 2. HELPER FUNCTION (*args)
# -----------------------------

def calculate_total(*values):
    """
    Accepts multiple numbers and returns their sum.
    Demonstrates *args.
    """
    total = 0

    for value in values:
        total += value

    return total


# -----------------------------
# 3. CALCULATE SUBTOTAL
# -----------------------------

def calculate_order_subtotal(order, products):
    subtotal = 0

    for item in order.get("items", []):
        product_id = item.get("product_id")
        quantity = item.get("quantity", 0)

        if product_id in products:
            price = products[product_id]["price"]
            subtotal += price * quantity

    return subtotal


# -----------------------------
# 4. CALCULATE DISCOUNT
# -----------------------------

def calculate_discount(subtotal):
    if subtotal >= 1000:
        return subtotal * 0.15

    elif subtotal >= 500:
        return subtotal * 0.10

    elif subtotal >= 200:
        return subtotal * 0.05

    else:
        return 0


# -----------------------------
# 5. CALCULATE SHIPPING
# -----------------------------

def calculate_shipping(subtotal):
    if subtotal >= 500:
        return 0

    else:
        return 20


# -----------------------------
# 6. VALIDATE ORDER
# -----------------------------

def validate_order(order, products):

    # Products dictionary empty check
    if not products:
        return False, "Product inventory is empty"

    # Order must be a dictionary
    if not isinstance(order, dict):
        return False, "Invalid order format"

    # Customer validation
    if not order.get("customer"):
        return False, "Customer name is missing"

    # Order ID validation
    if not order.get("order_id"):
        return False, "Order ID is missing"

    # Payment status validation
    payment_status = order.get("payment_status")

    if payment_status not in ["paid", "pending"]:
        return False, "Invalid payment status"

    # Items validation
    items = order.get("items")

    if not isinstance(items, list) or len(items) == 0:
        return False, "Order has no items"

    # Track quantities for duplicate products
    # Example: same product ordered twice
    requested_stock = {}

    for item in items:

        if not isinstance(item, dict):
            return False, "Invalid item format"

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        # Product ID validation
        if product_id not in products:
            return False, f"Unknown product ID: {product_id}"

        # Quantity must be an integer, not bool
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return False, "Quantity must be an integer"

        # Zero and negative quantities
        if quantity <= 0:
            return False, "Quantity must be greater than zero"

        # Accumulate repeated product quantities
        requested_stock[product_id] = (
            requested_stock.get(product_id, 0) + quantity
        )

    # Check inventory after accumulating all quantities
    for product_id, quantity in requested_stock.items():

        available_stock = products[product_id]["stock"]

        if quantity > available_stock:
            return False, (
                f"Insufficient stock for {products[product_id]['name']}. "
                f"Available: {available_stock}, Requested: {quantity}"
            )

    return True, "Order is valid"


# -----------------------------
# 7. PROCESS SINGLE ORDER
# **kwargs OPTIONS
# -----------------------------

def process_order(order, products, **options):

    # Default configurable options
    include_shipping = options.get("include_shipping", True)
    apply_discount = options.get("apply_discount", True)

    # Validate order
    is_valid, message = validate_order(order, products)

    # Invalid orders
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
            "items": []
        }

    # Calculate subtotal
    subtotal = calculate_order_subtotal(order, products)

    # Calculate discount
    if apply_discount:
        discount = calculate_discount(subtotal)
    else:
        discount = 0

    # Calculate shipping
    if include_shipping:
        shipping = calculate_shipping(subtotal)
    else:
        shipping = 0

    # Calculate final total
    total = calculate_total(subtotal, -discount, shipping)

    payment_status = order["payment_status"]

    # Paid order
    if payment_status == "paid":

        # Update stock ONLY after successful validation
        for item in order["items"]:
            product_id = item["product_id"]
            quantity = item["quantity"]

            products[product_id]["stock"] -= quantity

        status = "paid"

    # Pending order: no stock deduction
    else:
        status = "pending"

    # Return processed order details
    return {
        "order_id": order["order_id"],
        "customer": order["customer"],
        "status": status,
        "reason": "",
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
        "items": order["items"]
    }


# -----------------------------
# 8. PROCESS ALL ORDERS
# -----------------------------

def process_all_orders(orders, products, **options):

    processed_orders = []

    for order in orders:

        result = process_order(order, products, **options)

        processed_orders.append(result)

    return processed_orders


# -----------------------------
# 9. CUSTOMER REPORT
# -----------------------------

def generate_customer_report(processed_orders):

    customer_sales = {}

    for order in processed_orders:

        # Only paid orders contribute to customer sales
        if order["status"] == "paid":

            customer = order["customer"]
            total = order["total"]

            customer_sales[customer] = (
                customer_sales.get(customer, 0) + total
            )

    # Sort customers by sales using lambda
    sorted_customers = sorted(
        customer_sales.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return customer_sales, sorted_customers


# -----------------------------
# 10. PRODUCT REPORT
# -----------------------------

def generate_product_report(processed_orders, products):

    product_sales = {}

    for order in processed_orders:

        # Only paid orders count toward product sales
        if order["status"] == "paid":

            for item in order["items"]:

                product_id = item["product_id"]
                quantity = item["quantity"]

                product_sales[product_id] = (
                    product_sales.get(product_id, 0) + quantity
                )

    # Top selling products (handles ties)
    if product_sales:

        max_quantity = max(product_sales.values())

        top_product_ids = [
            product_id
            for product_id, quantity in product_sales.items()
            if quantity == max_quantity
        ]

    else:
        top_product_ids = []

    # Low stock products (stock <= 5)
    low_stock_products = [
        product["name"]
        for product in products.values()
        if product["stock"] <= 5
    ]

    # Unique categories using set
    categories = {
        product["category"]
        for product in products.values()
    }

    # Sort products by units sold using lambda
    sorted_products = sorted(
        product_sales.items(),
        key=lambda item: item[1],
        reverse=True
    )

    return product_sales, top_product_ids, low_stock_products, categories, sorted_products


# -----------------------------
# 11. COMPLETE SALES REPORT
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

    # Only paid orders count toward revenue
    total_revenue = sum(
        order["total"] for order in paid_orders
    )

    total_discount = sum(
        order["discount"] for order in paid_orders
    )

    total_shipping = sum(
        order["shipping"] for order in paid_orders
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

    # Top-selling product names (handles ties)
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

    # Extra customer details
    print("\nCustomer Sales:")

    if customer_sales:
        for customer, amount in sorted_customers:
            print(f"- {customer}: ${amount:.2f}")
    else:
        print("- None")

    # Extra product details
    print("\nProduct Sales:")

    if sorted_products:
        for product_id, quantity in sorted_products:
            product_name = products[product_id]["name"]
            print(f"- {product_name}: {quantity} units")
    else:
        print("- None")

    # Unique categories
    print("\nProduct Categories:")

    if categories:
        for category in sorted(categories):
            print(f"- {category}")
    else:
        print("- None")

    print("================================\n")


# -----------------------------
# 12. MAIN PROGRAM
# -----------------------------

def main():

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


# Run program
if __name__ == "__main__":
    main()
