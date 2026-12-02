import json
from pathlib import Path
from datetime import date, datetime, timezone

from api_client import WooCommerceClient


PACKING_DIR = Path("packing_records")
SHIPMENT_DIR = Path("shipment_records")


def validate_shipment_record(record, order_id):
    """Validate the structure and contents of a shipment record."""

    errors = []

    if not isinstance(record, dict):
        return ["Shipment record must be a dictionary."]

    if record.get("order_id") != order_id:
        errors.append("Shipment order ID does not match.")

    carrier = record.get("carrier")

    if not isinstance(carrier, str) or not carrier.strip():
        errors.append("Carrier name is missing or invalid.")

    tracking_number = record.get("tracking_number")

    if (
        not isinstance(tracking_number, str)
        or not tracking_number.strip()
    ):
        errors.append("Tracking number is missing or invalid.")

    shipment_date = record.get("shipment_date")

    if not isinstance(shipment_date, str):
        errors.append("Shipment date must be a string.")
    else:
        try:
            parsed_date = date.fromisoformat(shipment_date)

            if parsed_date.isoformat() != shipment_date:
                errors.append(
                    "Shipment date must use YYYY-MM-DD format."
                )
        except ValueError:
            errors.append("Shipment date is invalid.")

    if record.get("shipment_status") != "tracking_recorded":
        errors.append("Invalid shipment status.")

    created_at = record.get("created_at")

    if not isinstance(created_at, str) or not created_at.strip():
        errors.append("Shipment creation timestamp is missing.")
    else:
        try:
            datetime.fromisoformat(created_at)
        except ValueError:
            errors.append(
                "Shipment creation timestamp is invalid."
            )

    return errors


def validate_packing_record(record, order_id):
    """Validate a completed packing record before shipment."""

    errors = []

    if not isinstance(record, dict):
        return ["Packing record must be a dictionary."]

    if record.get("order_id") != order_id:
        errors.append("Packing record order ID does not match.")

    if record.get("packing_status") != "completed":
        errors.append("Packing status must be completed.")

    items = record.get("items")

    if not isinstance(items, dict) or not items:
        errors.append("Packing items must be a non-empty dictionary.")
        return errors

    calculated_ordered = 0
    calculated_packed = 0

    for item_key, item in items.items():

        if not isinstance(item, dict):
            errors.append(f"Packing item {item_key} must be a dictionary.")
            continue

        for field in ("line_item_id", "product_id"):
            value = item.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value <= 0
            ):
                errors.append(
                    f"Packing item {item_key}: Invalid {field}."
                )

        for field in ("name", "sku"):
            value = item.get(field)

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    f"Packing item {item_key}: Invalid {field}."
                )

        ordered = item.get("ordered_quantity")
        packed = item.get("packed_quantity")

        quantities_valid = all(
            isinstance(value, int)
            and not isinstance(value, bool)
            and value > 0
            for value in (ordered, packed)
        )

        if not quantities_valid:
            errors.append(
                f"Packing item {item_key}: Invalid quantities."
            )
            continue

        calculated_ordered += ordered
        calculated_packed += packed

        if packed != ordered:
            errors.append(
                f"Packing item {item_key}: Packed quantity "
                "does not match ordered quantity."
            )

        if item.get("item_status") != "packed":
            errors.append(
                f"Packing item {item_key}: Item is not marked packed."
            )

    for field, expected in (
        ("total_ordered", calculated_ordered),
        ("total_packed", calculated_packed)
    ):
        if record.get(field) != expected:
            errors.append(
                f"{field} does not match the calculated item total."
            )

    if calculated_ordered <= 0:
        errors.append("Total ordered quantity must be positive.")

    for field in ("created_at", "updated_at"):
        timestamp = record.get(field)

        if not isinstance(timestamp, str) or not timestamp.strip():
            errors.append(f"Missing or invalid {field} timestamp.")
        else:
            try:
                datetime.fromisoformat(timestamp)
            except ValueError:
                errors.append(f"Invalid {field} timestamp.")

    return errors


def check_shipment_eligibility(order_id, order, packing_record):
    errors = []

    valid_order_id = (
        (
            isinstance(order_id, int)
            and not isinstance(order_id, bool)
            and order_id > 0
        )
        or (
            isinstance(order_id, str)
            and order_id.startswith("TEST-")
            and order_id[5:].isdigit()
        )
    )

    if not valid_order_id:
        errors.append("Invalid order ID.")
        return errors

    if not isinstance(order, dict):
        errors.append("Invalid order data. Expected a dictionary.")
        return errors

    if not isinstance(packing_record, dict):
        errors.append("Invalid packing record. Expected a dictionary.")
        return errors

    # Only accepted processing orders can proceed to dispatch preparation.
    if order.get("status") != "processing":
        errors.append(
            f"Order status is '{order.get('status')}'. "
            "Required status: 'processing'."
        )

    if not packing_record:
        errors.append("Packing record not found.")
        return errors

    if packing_record.get("packing_status") != "completed":
        errors.append("Packing is not completed.")

    if (
        packing_record.get("total_packed")
        != packing_record.get("total_ordered")
    ):
        errors.append("Packed quantity does not match ordered quantity.")

    for item in packing_record.get("items", {}).values():
        if item.get("packed_quantity") != item.get("ordered_quantity"):
            errors.append(
                f"Packing incomplete for product: {item.get('name')}"
            )

    return errors


def save_shipment(order_id, order):
    print("\nSHIPMENT DETAILS")
    print("-" * 55)

    carrier = input("Enter carrier name: ").strip()
    tracking_number = input("Enter tracking number: ").strip()

    if not carrier or not tracking_number:
        print("ERROR: Carrier and tracking number are required.")
        return

    while True:
        shipment_date = input(
            f"Shipment date (YYYY-MM-DD, default {date.today()}): "
        ).strip()

        if not shipment_date:
            shipment_date = date.today().isoformat()

        try:
            parsed_date = date.fromisoformat(shipment_date)

            if parsed_date.isoformat() != shipment_date:
                print("Invalid date. Use YYYY-MM-DD.")
                continue

            break

        except ValueError:
            print("Invalid date. Use YYYY-MM-DD.")

    record = {
        "order_id": order_id,
        "carrier": carrier,
        "tracking_number": tracking_number,
        "shipment_date": shipment_date,
        "shipment_status": "tracking_recorded",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Local tracking record only. "
            "This does not confirm physical handover to the carrier."
        )
    }

    SHIPMENT_DIR.mkdir(parents=True, exist_ok=True)

    record_path = SHIPMENT_DIR / f"order_{order_id}.json"

    validation_errors = validate_shipment_record(
        record,
        order_id
    )

    if validation_errors:
        print("\nERROR: Shipment record validation failed.")

        for error in validation_errors:
            print("[INVALID]", error)

        return

    if record_path.exists():
        print("\nERROR: A shipment record already exists.")
        print("Existing shipment information will not be overwritten.")
        print("File:", record_path)
        return

    with record_path.open("w", encoding="utf-8") as file:
        json.dump(record, file, indent=4)

    print("\nSHIPMENT TRACKING RECORD SAVED")
    print("-" * 55)
    print("Order ID       :", order_id)
    print("Carrier        :", carrier)
    print("Tracking number:", tracking_number)
    print("Shipment date  :", shipment_date)
    print("Status         : tracking_recorded")
    print("Saved to       :", record_path)
    print("\nNote: WooCommerce order was not modified.")


def process_shipment(order_id):

    if (
        isinstance(order_id, bool)
        or not isinstance(order_id, int)
        or order_id <= 0
    ):
        print("ERROR: Invalid order ID.")
        print("A positive integer is required.")
        return

    client = WooCommerceClient()

    print("=" * 60)
    print("NOREVIA TECHNOLOGIES - SHIPMENT MANAGEMENT")
    print("=" * 60)

    try:
        order = client.request("GET", f"orders/{order_id}")
    except Exception as error:
        print("ERROR: Unable to retrieve WooCommerce order.")
        print(error)
        return

    if not isinstance(order, dict):
        print("ERROR: Invalid WooCommerce order response.")
        print("Expected an order dictionary.")
        return

    if order.get("id") != order_id:
        print("ERROR: Retrieved order ID does not match.")
        return

    if not isinstance(order.get("status"), str):
        print("ERROR: WooCommerce order status is missing or invalid.")
        return

    packing_path = PACKING_DIR / f"order_{order_id}.json"

    if not packing_path.exists():
        packing_record = None
    else:
        try:
            with packing_path.open("r", encoding="utf-8") as file:
                packing_record = json.load(file)
        except (json.JSONDecodeError, OSError) as error:
            print("ERROR: Unable to read packing record.")
            print(error)
            return

    if packing_record is not None:
        packing_errors = validate_packing_record(
            packing_record,
            order_id
        )

        if packing_errors:
            print("\nERROR: Packing record validation failed.")

            for error in packing_errors:
                print("[INVALID]", error)

            print("\nShipment processing has been blocked.")
            return

    print(f"\nOrder ID     : #{order_id}")
    print(f"Order Status : {order.get('status')}")
    print(
        "Packing Status:",
        packing_record.get("packing_status")
        if packing_record else "Not available"
    )

    errors = check_shipment_eligibility(
        order_id, order, packing_record
    )

    print("\nSHIPMENT ELIGIBILITY")
    print("-" * 60)

    if errors:
        print("DISPATCH PREPARATION: BLOCKED")

        for error in errors:
            print(f"[BLOCKED] {error}")

        print("\nNo shipment tracking record was created.")
        print("No WooCommerce order information was changed.")
        return

    print("DISPATCH PREPARATION: ELIGIBLE")
    print("Packing and order status checks passed.")

    save_shipment(order_id, order)


if __name__ == "__main__":
    process_shipment(484)
