from api_client import WooCommerceClient, WooCommerceAPIError


def _check_product_stock(product: dict, quantity: int) -> dict:
    """Check whether a product has sufficient stock."""

    stock_status = product.get("stock_status", "instock")
    manage_stock = product.get("manage_stock", False)
    stock_quantity = product.get("stock_quantity")

    if stock_status != "instock":
        return {
            "available": False,
            "reason": f"Product stock status is {stock_status}.",
        }

    if manage_stock:
        if stock_quantity is None:
            return {
                "available": False,
                "reason": "Stock is managed but quantity is unavailable.",
            }

        if stock_quantity < quantity:
            return {
                "available": False,
                "reason": (
                    f"Insufficient stock. Available: {stock_quantity}; "
                    f"requested: {quantity}."
                ),
            }

    return {
        "available": True,
        "reason": "Product is available.",
    }


def _classify_product(product: dict) -> str:
    """Classify a WooCommerce product."""

    if product.get("downloadable") or product.get("virtual"):
        return "digital"

    return "physical"


def preview_order_fulfillment(
    client: WooCommerceClient,
    order_id: int,
) -> dict:
    """
    Generate a read-only fulfillment preview.

    This function does not update orders, payments, stock,
    shipment information, or download permissions.
    """

    if (
        isinstance(order_id, bool)
        or not isinstance(order_id, int)
        or order_id <= 0
    ):
        raise ValueError("Order ID must be a positive integer.")

    order = client.request(
        method="GET",
        endpoint=f"orders/{order_id}",
    )

    if not isinstance(order, dict) or not order.get("id"):
        raise WooCommerceAPIError(
            "Invalid order response received from WooCommerce."
        )

    order_status = order.get("status", "")
    payment_method = order.get("payment_method", "")
    date_paid = order.get("date_paid")
    is_paid = bool(date_paid)

    line_items = order.get("line_items", [])

    if not isinstance(line_items, list) or not line_items:
        return {
            "order_id": order_id,
            "order_status": order_status,
            "payment_method": payment_method,
            "is_paid": is_paid,
            "fulfillment_type": "unknown",
            "eligible_for_fulfillment": False,
            "message": "Order has no valid line items.",
            "items": [],
        }

    items = []
    product_types = set()
    all_products_available = True

    for line_item in line_items:
        product_id = line_item.get("product_id")
        quantity = line_item.get("quantity", 0)

        if (
            isinstance(product_id, bool)
            or not isinstance(product_id, int)
            or product_id <= 0
            or isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or quantity <= 0
        ):
            items.append({
                "product_id": product_id,
                "name": line_item.get("name"),
                "quantity": quantity,
                "available": False,
                "reason": "Invalid product ID or quantity.",
            })
            all_products_available = False
            continue

        product = client.request(
            method="GET",
            endpoint=f"products/{product_id}",
        )

        if not isinstance(product, dict) or not product.get("id"):
            raise WooCommerceAPIError(
                f"Invalid product response for product {product_id}."
            )

        product_type = _classify_product(product)
        product_types.add(product_type)

        stock_check = _check_product_stock(product, quantity)

        if not stock_check["available"]:
            all_products_available = False

        items.append({
            "product_id": product_id,
            "name": product.get("name"),
            "sku": product.get("sku"),
            "quantity": quantity,
            "product_type": product_type,
            "stock_status": product.get("stock_status"),
            "manage_stock": product.get("manage_stock"),
            "stock_quantity": product.get("stock_quantity"),
            "virtual": product.get("virtual"),
            "downloadable": product.get("downloadable"),
            "shipping_required": product.get("shipping_required"),
            "available": stock_check["available"],
            "reason": stock_check["reason"],
        })

    if product_types == {"digital"}:
        fulfillment_type = "digital"
    elif product_types == {"physical"}:
        fulfillment_type = "physical"
    elif product_types == {"digital", "physical"}:
        fulfillment_type = "mixed"
    else:
        fulfillment_type = "unknown"

    # Digital products require confirmed payment.
    # Physical COD orders can be prepared for dispatch
    # with payment collected at delivery.
    if fulfillment_type == "digital":
        payment_eligible = is_paid
        payment_message = (
            "Payment confirmed."
            if is_paid
            else "Digital fulfillment requires confirmed payment."
        )

    elif fulfillment_type == "physical":
        payment_eligible = (
            is_paid or payment_method == "cod"
        )
        payment_message = (
            "Payment confirmed."
            if is_paid
            else "COD order: payment must be collected on delivery."
            if payment_method == "cod"
            else "Payment must be confirmed before fulfillment."
        )

    else:
        # Mixed orders require payment before releasing
        # any digital content.
        payment_eligible = is_paid
        payment_message = (
            "Payment confirmed."
            if is_paid
            else "Mixed orders require confirmed payment."
        )

    valid_order_status = order_status in {
        "pending",
        "on-hold",
        "processing",
    }

    eligible = (
        all_products_available
        and payment_eligible
        and valid_order_status
        and fulfillment_type != "unknown"
    )

    if not valid_order_status:
        message = f"Order status '{order_status}' is not eligible."
    elif not all_products_available:
        message = "One or more products are unavailable."
    elif not payment_eligible:
        message = payment_message
    else:
        message = "Order passed the fulfillment preview checks."

    return {
        "order_id": order_id,
        "order_number": order.get("number"),
        "order_status": order_status,
        "currency": order.get("currency"),
        "total": order.get("total"),
        "payment_method": payment_method,
        "payment_method_title": order.get("payment_method_title"),
        "is_paid": is_paid,
        "date_paid": date_paid,
        "fulfillment_type": fulfillment_type,
        "products_available": all_products_available,
        "payment_eligible": payment_eligible,
        "eligible_for_fulfillment": eligible,
        "payment_message": payment_message,
        "message": message,
        "items": items,
    }
