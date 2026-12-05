"""
Payment Gateway Service Abstraction.

Supports:
- Cash on Delivery ('cod') -> pending payment, stock reserved only on confirmation
- Simulated Test Payment ('test_card') -> simulates gateway success/decline cleanly
Designed with an extensible provider interface for future real payment gateways
(e.g., Stripe, PayPal, JazzCash/EasyPaisa).
"""

import uuid


SUPPORTED_PAYMENT_METHODS = {
    "cod": {
        "id": "cod",
        "name": "Cash on Delivery",
        "description": "Pay in cash when your package arrives. Order stays pending until payment is collected.",
        "provider": "cash_on_delivery",
    },
    "test_card": {
        "id": "test_card",
        "name": "Simulated Test Card Payment",
        "description": "Test payment mode (no real money charged). Supports instant success or simulated decline.",
        "provider": "simulated_gateway",
    },
}


def get_available_payment_methods() -> list[dict]:
    return list(SUPPORTED_PAYMENT_METHODS.values())


def process_payment_intent(
    *,
    payment_method: str,
    amount: float,
    order_code: str,
    simulation_outcome: str = "success",
) -> dict:
    """Process a payment intent without pretending real funds are charged."""
    if payment_method == "cod":
        return {
            "status": "pending",
            "provider": "cash_on_delivery",
            "transaction_ref": f"COD-{order_code}-{uuid.uuid4().hex[:6].upper()}",
            "message": "Cash on Delivery selected. Payment will be collected upon delivery.",
            "metadata": {"mode": "cod", "simulated": False},
        }

    if payment_method == "test_card":
        if simulation_outcome == "fail":
            return {
                "status": "failed",
                "provider": "simulated_gateway",
                "transaction_ref": f"SIM-FAIL-{order_code}-{uuid.uuid4().hex[:6].upper()}",
                "message": "Simulated test payment was declined. Please retry or choose Cash on Delivery.",
                "metadata": {"mode": "test_simulation", "outcome": "declined"},
            }

        return {
            "status": "paid",
            "provider": "simulated_gateway",
            "transaction_ref": f"SIM-OK-{order_code}-{uuid.uuid4().hex[:6].upper()}",
            "message": "Simulated test payment approved (test mode — no real charge).",
            "metadata": {"mode": "test_simulation", "outcome": "approved", "amount": round(amount, 2)},
        }

    return {
        "status": "failed",
        "provider": "unknown",
        "transaction_ref": f"ERR-{uuid.uuid4().hex[:8].upper()}",
        "message": f"Unsupported payment method: {payment_method}",
        "metadata": {},
    }
