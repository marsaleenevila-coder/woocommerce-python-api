from api_client import WooCommerceClient


def validate_order_packing(order_id):
    client = WooCommerceClient()

    print("=" * 60)
    print("NOREVIA TECHNOLOGIES - PACKING VALIDATION")
    print("=" * 60)

    # Retrieve order
    try:
        order = client.request("GET", f"orders/{order_id}")
    except Exception as error:
        print(f"ERROR: Unable to retrieve order #{order_id}")
        print(error)
        return False

    order_status = order.get("status", "unknown")

    print(f"Order ID     : #{order_id}")
    print(f"Order Status : {order_status}")
    print(f"Order Total  : {order.get('currency', '')} {order.get('total', '')}")

    physical_items = []
    errors = []
    skipped_items = []
    total_quantity = 0

    print("\nPRODUCT VALIDATION")
    print("-" * 60)

    for item in order.get("line_items", []):

        product_id = item.get("product_id")
        product_name = item.get("name", "Unknown product")
        quantity = item.get("quantity", 0)

        # Validate product ID
        if not product_id:
            errors.append(f"{product_name}: Missing product ID")
            continue

        # Retrieve product information
        try:
            product = client.request(
                "GET",
                f"products/{product_id}"
            )
        except Exception as error:
            errors.append(
                f"{product_name}: Unable to retrieve product #{product_id}"
            )
            print(f"ERROR: Product #{product_id} could not be retrieved")
            continue

        # Exclude virtual and downloadable products
        if product.get("virtual") or product.get("downloadable"):
            skipped_items.append(product_name)
            print(f"SKIPPED: {product_name} (Digital product)")
            continue

        # Validate SKU
        sku = product.get("sku", "").strip()

        if not sku:
            errors.append(f"{product_name}: Missing SKU")

        # Validate quantity
        if not isinstance(quantity, int) or quantity <= 0:
            errors.append(
                f"{product_name}: Invalid quantity ({quantity})"
            )

        physical_items.append({
            "product_id": product_id,
            "name": product_name,
            "sku": sku,
            "quantity": quantity
        })

        if isinstance(quantity, int) and quantity > 0:
            total_quantity += quantity

        print(f"\nProduct   : {product_name}")
        print(f"Product ID: {product_id}")
        print(f"SKU       : {sku or 'MISSING'}")
        print(f"Quantity  : {quantity}")

    # Packing validation summary
    print("\n" + "=" * 60)
    print("PACKING VALIDATION SUMMARY")
    print("=" * 60)

    print(f"Physical products : {len(physical_items)}")
    print(f"Total units       : {total_quantity}")
    print(f"Skipped products  : {len(skipped_items)}")
    print(f"Validation errors : {len(errors)}")

    if errors:
        print("\nVALIDATION ERRORS")
        for error in errors:
            print(f"[FAIL] {error}")

    packing_valid = len(physical_items) > 0 and len(errors) == 0

    print("\nPACKING VALIDATION:", "PASSED" if packing_valid else "FAILED")

    # A valid packing list does not mean the order is eligible for dispatch.
    dispatch_authorized = (
        packing_valid
        and order_status in ("processing", "completed")
    )

    print(
        "DISPATCH ELIGIBILITY:",
        "ELIGIBLE" if dispatch_authorized else "BLOCKED"
    )

    if not dispatch_authorized:
        print(
            "Reason: Order status or packing validation "
            "does not permit dispatch."
        )

    print("\nNOTE: This script only validates. It does not")
    print("change order status or mark products as packed.")
    print("=" * 60)

    return packing_valid


if __name__ == "__main__":
    validate_order_packing(484)
