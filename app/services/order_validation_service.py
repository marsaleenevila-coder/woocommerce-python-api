from api_client import WooCommerceClient
from app.services.fulfillment_service import preview_order_fulfillment


def validate_order_for_processing(
    client: WooCommerceClient,
    order_id: int,
) -> dict:
    """
    Validate an order before fulfillment processing.

    This function is read-only. It does not update the order,
    payment status, stock, or download permissions.
    """

    if order_id <= 0:
        raise ValueError("Order ID must be greater than zero.")

    # Retrieve the order.
    order = client.request(
        method="GET",
        endpoint=f"orders/{order_id}",
    )

    if not isinstance(order, dict) or not order.get("id"):
        raise ValueError("Invalid order response received.")

    # Reuse the existing fulfillment preview.
    preview = preview_order_fulfillment(
        client=client,
        order_id=order_id,
    )

    checks = []

    def add_check(name, passed, message):
        checks.append({
            "check": name,
            "passed": bool(passed),
            "message": message,
        })

    # 1. Order status validation.
    order_status = order.get("status", "")

    allowed_statuses = {
        "on-hold",
        "processing",
    }

    add_check(
        "order_status",
        order_status in allowed_statuses,
        (
            f"Order status '{order_status}' is valid."
            if order_status in allowed_statuses
            else f"Order status '{order_status}' cannot proceed."
        ),
    )

    # 2. Order items validation.
    line_items = order.get("line_items", [])

    valid_items = (
        isinstance(line_items, list)
        and len(line_items) > 0
        and all(
            isinstance(item, dict)
            and item.get("product_id")
            and isinstance(item.get("quantity"), int)
            and item.get("quantity", 0) > 0
            for item in line_items
        )
    )

    add_check(
        "order_items",
        valid_items,
        (
            "Order contains valid products and quantities."
            if valid_items
            else "Order contains missing or invalid products or quantities."
        ),
    )

    # 3. Customer email validation.
    billing = order.get("billing") or {}
    customer_email = billing.get("email", "").strip()

    add_check(
        "customer_email",
        bool(customer_email),
        (
            "Customer email is available."
            if customer_email
            else "Customer email is missing."
        ),
    )

    # 4. Product availability validation.
    add_check(
        "product_availability",
        preview.get("products_available", False),
        (
            "All products passed the stock availability check."
            if preview.get("products_available")
            else "One or more products are unavailable."
        ),
    )

    # 5. Product publication and purchasability.
    product_checks_passed = True

    for item in preview.get("items", []):
        product_id = item.get("product_id")

        if not product_id:
            product_checks_passed = False
            continue

        product = client.request(
            method="GET",
            endpoint=f"products/{product_id}",
        )

        is_published = (
            isinstance(product, dict)
            and product.get("status") == "publish"
        )

        is_purchasable = (
            isinstance(product, dict)
            and product.get("purchasable") is True
        )

        if not is_published or not is_purchasable:
            product_checks_passed = False

    add_check(
        "product_validation",
        product_checks_passed,
        (
            "All products are published and purchasable."
            if product_checks_passed
            else "One or more products are unpublished or not purchasable."
        ),
    )

    # 6. Payment validation.
    payment_eligible = preview.get("payment_eligible", False)

    add_check(
        "payment_validation",
        payment_eligible,
        preview.get(
            "payment_message",
            "Payment requirements were not satisfied.",
        ),
    )

    # 7. Shipping address validation for physical/mixed orders.
    fulfillment_type = preview.get("fulfillment_type")

    if fulfillment_type in {"physical", "mixed"}:
        shipping = order.get("shipping") or {}

        required_shipping_fields = [
            "first_name",
            "last_name",
            "address_1",
            "city",
            "postcode",
            "country",
        ]

        missing_fields = [
            field
            for field in required_shipping_fields
            if not str(shipping.get(field, "")).strip()
        ]

        shipping_valid = len(missing_fields) == 0

        add_check(
            "shipping_address",
            shipping_valid,
            (
                "Shipping address is complete."
                if shipping_valid
                else (
                    "Missing shipping details: "
                    + ", ".join(missing_fields)
                ),
            ),
        )

    # 8. Fulfillment type validation.
    valid_fulfillment_type = fulfillment_type in {
        "digital",
        "physical",
        "mixed",
    }

    add_check(
        "fulfillment_type",
        valid_fulfillment_type,
        (
            f"Fulfillment type identified as '{fulfillment_type}'."
            if valid_fulfillment_type
            else "Unable to identify the fulfillment type."
        ),
    )

    # Final validation decision.
    validation_passed = all(
        check["passed"] for check in checks
    )

    if not validation_passed:
        message = "Order validation failed. Resolve the failed checks."
    else:
        message = "Order validation passed. It can proceed to the next stage."

    return {
        "order_id": order_id,
        "order_number": order.get("number"),
        "order_status": order_status,
        "fulfillment_type": fulfillment_type,
        "payment_method": order.get("payment_method"),
        "is_paid": bool(order.get("date_paid")),
        "validation_passed": validation_passed,
        "can_process": validation_passed,
        "message": message,
        "checks": checks,
    }
