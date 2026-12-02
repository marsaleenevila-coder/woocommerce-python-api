from datetime import datetime, timezone

from api_client import WooCommerceClient, WooCommerceAPIError


def _check_download_permission(permission: dict) -> dict:
    """Check whether a download permission is still usable."""

    remaining = permission.get("downloads_remaining")
    expires = permission.get("access_expires")

    # Check remaining downloads.
    if remaining not in (None, "", "-1"):
        try:
            if int(remaining) <= 0:
                return {
                    "valid": False,
                    "reason": "Download limit has been reached.",
                }
        except (TypeError, ValueError):
            return {
                "valid": False,
                "reason": "Invalid download limit information.",
            }

    # Check expiration.
    if expires not in (None, "", "never"):
        try:
            expiry_date = datetime.fromisoformat(
                str(expires).replace("Z", "+00:00")
            )

            if expiry_date.tzinfo is None:
                expiry_date = expiry_date.replace(
                    tzinfo=timezone.utc
                )

            if datetime.now(timezone.utc) >= expiry_date:
                return {
                    "valid": False,
                    "reason": "Download permission has expired.",
                }

        except ValueError:
            return {
                "valid": False,
                "reason": "Unable to verify download expiration.",
            }

    return {
        "valid": True,
        "reason": "Download permission is available.",
    }


def verify_digital_download_permissions(
    client: WooCommerceClient,
    order_id: int,
) -> dict:
    """
    Verify digital download permissions for a WooCommerce order.

    Read-only operation:
    - Does not create permissions.
    - Does not grant or revoke access.
    - Does not change payment or order status.
    - Does not expose download URLs.
    """

    if order_id <= 0:
        raise ValueError("Order ID must be greater than zero.")

    # Retrieve order.
    order = client.request(
        method="GET",
        endpoint=f"orders/{order_id}",
    )

    if not isinstance(order, dict) or not order.get("id"):
        raise WooCommerceAPIError(
            "Invalid order response received."
        )

    customer_id = order.get("customer_id", 0)
    order_status = order.get("status", "")
    is_paid = bool(order.get("date_paid"))

    line_items = order.get("line_items", [])

    if not isinstance(line_items, list) or not line_items:
        return {
            "order_id": order_id,
            "message": "Order has no valid line items.",
            "verification_passed": False,
            "items": [],
        }

    # Retrieve product details and identify downloadable items.
    downloadable_items = []

    for line_item in line_items:
        product_id = line_item.get("product_id")

        if not product_id:
            continue

        product = client.request(
            method="GET",
            endpoint=f"products/{product_id}",
        )

        if not isinstance(product, dict) or not product.get("id"):
            raise WooCommerceAPIError(
                f"Invalid product response for product {product_id}."
            )

        if product.get("downloadable"):
            downloadable_items.append({
                "product_id": product_id,
                "product_name": product.get("name"),
                "quantity": line_item.get("quantity"),
                "downloadable_files_configured": bool(
                    product.get("downloads")
                ),
            })

    if not downloadable_items:
        return {
            "order_id": order_id,
            "order_status": order_status,
            "is_paid": is_paid,
            "message": "This order contains no downloadable products.",
            "verification_passed": True,
            "items": [],
        }

    # Customer download permissions require a customer account ID.
    if not customer_id:
        return {
            "order_id": order_id,
            "customer_id": customer_id,
            "order_status": order_status,
            "is_paid": is_paid,
            "message": (
                "Guest order detected. The customer downloads "
                "endpoint cannot verify permissions using a "
                "customer ID of zero."
            ),
            "verification_passed": False,
            "items": [
                {
                    **item,
                    "permission_found": None,
                    "permission_valid": False,
                    "access_authorized": False,
                    "reason": (
                        "Guest customer permissions require "
                        "another verification method."
                    ),
                }
                for item in downloadable_items
            ],
        }

    # Retrieve customer download permissions.
    permissions = client.request(
        method="GET",
        endpoint=f"customers/{customer_id}/downloads",
    )

    if not isinstance(permissions, list):
        raise WooCommerceAPIError(
            "Invalid customer download permissions response."
        )

    # Only consider permissions belonging to this order.
    order_permissions = [
        permission
        for permission in permissions
        if permission.get("order_id") == order_id
    ]

    results = []

    for item in downloadable_items:
        matching_permissions = [
            permission
            for permission in order_permissions
            if permission.get("product_id") == item["product_id"]
        ]

        permission_results = []

        for permission in matching_permissions:
            permission_check = _check_download_permission(
                permission
            )

            permission_results.append({
                "download_name": permission.get("download_name"),
                "downloads_remaining": permission.get(
                    "downloads_remaining"
                ),
                "access_expires": permission.get("access_expires"),
                "valid": permission_check["valid"],
                "reason": permission_check["reason"],
            })

        permission_found = len(permission_results) > 0

        permission_valid = (
            permission_found
            and all(
                permission["valid"]
                for permission in permission_results
            )
        )

        # Payment and order status are separate authorization checks.
        payment_confirmed = is_paid

        status_allows_download = order_status in {
            "processing",
            "completed",
        }

        access_authorized = (
            permission_valid
            and payment_confirmed
            and status_allows_download
        )

        if not permission_found:
            reason = "No download permission found for this order."
        elif not permission_valid:
            reason = "One or more download permissions are unavailable."
        elif not payment_confirmed:
            reason = "Payment has not been confirmed."
        elif not status_allows_download:
            reason = (
                f"Order status '{order_status}' does not allow "
                "download access."
            )
        else:
            reason = "Download permission and payment checks passed."

        results.append({
            **item,
            "permission_found": permission_found,
            "permission_valid": permission_valid,
            "payment_confirmed": payment_confirmed,
            "access_authorized": access_authorized,
            "permissions": permission_results,
            "reason": reason,
        })

    all_authorized = (
        len(results) == len(downloadable_items)
        and all(item["access_authorized"] for item in results)
    )

    return {
        "order_id": order_id,
        "customer_id": customer_id,
        "order_status": order_status,
        "is_paid": is_paid,
        "downloadable_products": len(downloadable_items),
        "verification_passed": all_authorized,
        "message": (
            "All digital download permissions are verified."
            if all_authorized
            else "Digital download verification failed or access is not authorized."
        ),
        "items": results,
    }
