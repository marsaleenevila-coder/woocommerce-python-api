from urllib.parse import urlparse

from api_client import WooCommerceClient


def _validate_tracking_url(value):
    """Return a valid HTTP(S) tracking URL or None."""

    if value is None or value == "":
        return None

    if not isinstance(value, str):
        raise ValueError("Tracking URL must be a string.")

    parsed = urlparse(value)

    try:
        parsed.port
    except ValueError as error:
        raise ValueError(
            "Tracking URL must be a valid HTTP or HTTPS URL."
        ) from error

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.netloc
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("Tracking URL must be a valid HTTP or HTTPS URL.")

    return value


def _extract_metadata(metadata):
    """Convert fulfillment metadata into a dictionary safely."""

    if not isinstance(metadata, list):
        raise ValueError("Fulfillment metadata must be a list.")

    values = {}

    for entry in metadata:
        if not isinstance(entry, dict):
            raise ValueError("Each metadata entry must be a dictionary.")

        key = entry.get("key")

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Metadata key must be a non-empty string.")

        if key in values:
            raise ValueError(f"Duplicate metadata key: {key}")

        values[key] = entry.get("value")

    return values


def retrieve_order_tracking(
    client: WooCommerceClient,
    order_id: int,
):
    """Retrieve read-only shipment tracking information for an order."""

    if (
        not isinstance(order_id, int)
        or isinstance(order_id, bool)
        or order_id <= 0
    ):
        raise ValueError("Order ID must be a positive integer.")

    fulfillments = client.request(
        "GET",
        f"orders/{order_id}/fulfillments",
    )

    if not isinstance(fulfillments, list):
        raise ValueError("Invalid fulfillment response from WooCommerce.")

    shipments = []

    for fulfillment in fulfillments:
        if not isinstance(fulfillment, dict):
            continue

        fulfillment_id = fulfillment.get("id")

        if (
            not isinstance(fulfillment_id, int)
            or isinstance(fulfillment_id, bool)
            or fulfillment_id <= 0
        ):
            continue

        metadata = client.request(
            "GET",
            f"orders/{order_id}/fulfillments/{fulfillment_id}/metadata",
        )

        metadata_values = _extract_metadata(metadata)

        provider = metadata_values.get("_shipment_provider")
        custom_provider = metadata_values.get("_provider_name")

        if provider == "other" and isinstance(custom_provider, str):
            provider = custom_provider.strip() or provider

        if not isinstance(provider, str) or not provider.strip():
            provider = None

        tracking_number = metadata_values.get("_tracking_number")

        if (
            not isinstance(tracking_number, str)
            or not tracking_number.strip()
        ):
            tracking_number = None

        tracking_url = _validate_tracking_url(
            metadata_values.get("_tracking_url")
        )

        shipments.append({
            "fulfillment_id": fulfillment_id,
            "status": fulfillment.get("status"),
            "is_fulfilled": str(
                fulfillment.get("is_fulfilled", "")
            ).lower() in ("1", "true"),
            "shipment_provider": provider,
            "tracking_number": tracking_number,
            "tracking_url": tracking_url,
            "dispatch_date": metadata_values.get("_date_fulfilled"),
        })

    return {
        "order_id": order_id,
        "fulfillments": shipments,
    }
