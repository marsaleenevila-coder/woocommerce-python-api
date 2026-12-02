import json
from pathlib import Path
from datetime import datetime, timezone
from shipment import validate_shipment_record
SHIPMENT_DIR = Path("shipment_records")
DELIVERY_DIR = Path("delivery_records")

ALLOWED_STATUSES = {
    "in_transit",
    "out_for_delivery",
    "delivered",
    "delivery_failed"
}
ALLOWED_TRANSITIONS = {
    "pending": {"in_transit"},
    "in_transit": {"out_for_delivery", "delivery_failed"},
    "out_for_delivery": {"delivered", "delivery_failed"},
    "delivery_failed": {"in_transit"},
    "delivered": set()
}

def load_shipment(order_id):
    path = SHIPMENT_DIR / f"order_{order_id}.json"

    if not path.exists():
        print("ERROR: Shipment record not found.")
        return None

    try:
        with path.open("r", encoding="utf-8") as file:
            shipment = json.load(file)
    except (OSError, json.JSONDecodeError):
        print("ERROR: Unable to read shipment record.")
        return None

    errors = validate_shipment_record(shipment, order_id)

    if errors:
        print("ERROR: Shipment record validation failed.")

        for error in errors:
            print("[INVALID]", error)

        return None

    return shipment



def load_delivery_record(order_id):
    path = DELIVERY_DIR / f"order_{order_id}.json"

    if not path.exists():
        return {
            "order_id": order_id,
            "delivery_status": "pending",
            "events": []
        }

    try:
        with path.open("r", encoding="utf-8") as file:
            record = json.load(file)

    except (OSError, json.JSONDecodeError):
        print("ERROR: Unable to read delivery record.")
        return None

    errors = validate_delivery_record(record, order_id)

    if errors:
        print("ERROR: Delivery record validation failed.")

        for error in errors:
            print("[INVALID]", error)

        return None

    return record



def validate_delivery_record(record, order_id):
    """Validate the structure and contents of a delivery record."""

    errors = []

    if not isinstance(record, dict):
        return ["Delivery record must be a dictionary."]

    if record.get("order_id") != order_id:
        errors.append("Delivery order ID does not match.")

    status = record.get("delivery_status")

    if status not in ALLOWED_STATUSES | {"pending"}:
        errors.append("Invalid delivery status.")

    events = record.get("events")

    if not isinstance(events, list):
        errors.append("Delivery events must be a list.")
        return errors

    for index, event in enumerate(events, start=1):

        if not isinstance(event, dict):
            errors.append(
                f"Event {index} must be a dictionary."
            )
            continue

        if event.get("status") not in ALLOWED_STATUSES:
            errors.append(
                f"Event {index} has an invalid status."
            )

        timestamp = event.get("timestamp")

        if not isinstance(timestamp, str) or not timestamp.strip():
            errors.append(
                f"Event {index} has an invalid timestamp."
            )
        else:
            try:
                datetime.fromisoformat(timestamp)
            except ValueError:
                errors.append(
                    f"Event {index} timestamp is not a valid ISO date."
                )

        if not isinstance(event.get("notes"), str):
            errors.append(
                f"Event {index} notes must be a string."
            )

    if status == "delivered":
        delivery_date = record.get("delivery_date")

        if not isinstance(delivery_date, str) or not delivery_date.strip():
            errors.append(
                "Delivered record must contain a delivery date."
            )

    return errors


def record_delivery_event(order_id):
    shipment = load_shipment(order_id)

    if not shipment:
        return

    if shipment.get("shipment_status") != "tracking_recorded":
        print("ERROR: Shipment is not ready for delivery tracking.")
        return

    record = load_delivery_record(order_id)

    if record is None:
        return

    if record.get("delivery_status") == "delivered":
        print("Delivery is already marked as delivered.")
        return

    print("=" * 60)
    print("NOREVIA TECHNOLOGIES - DELIVERY CONFIRMATION")
    print("=" * 60)

    print("Order ID       :", order_id)
    print("Carrier        :", shipment["carrier"])
    print("Tracking Number:", shipment["tracking_number"])
    print("Current Status :", record["delivery_status"])

    print("\nAVAILABLE DELIVERY STATUSES")
    print("-" * 60)

    statuses = [
    "in_transit",
    "out_for_delivery",
    "delivered",
    "delivery_failed"
    ]

    for index, status in enumerate(statuses, start=1):
        print(f"{index}. {status}")

    while True:
        choice = input("\nSelect delivery status (1-4): ").strip()

        if choice.isdigit() and 1 <= int(choice) <= len(statuses):
            new_status = statuses[int(choice) - 1]
            break

        print("Invalid selection. Please enter 1, 2, 3, or 4.")

    current_status = record["delivery_status"]

    allowed_next_statuses = ALLOWED_TRANSITIONS.get(
        current_status, set()
    )

    if new_status not in allowed_next_statuses:
        print(
            f"ERROR: Invalid status transition: "
            f"{current_status} -> {new_status}"
        )
        return
    if new_status == "delivered":
        print(
            "\nConfirm that delivery is actually verified "
            "in this simulation."
        )
        confirmation = input(
            "Type CONFIRM to record delivered: "
        ).strip()

        if confirmation != "CONFIRM":
            print("Delivery confirmation cancelled.")
            return

    notes = input("Enter delivery notes (optional): ").strip()

    timestamp = datetime.now(timezone.utc).isoformat()

    event = {
        "status": new_status,
        "timestamp": timestamp,
        "notes": notes
    }

    record["order_id"] = order_id
    record["carrier"] = shipment["carrier"]
    record["tracking_number"] = shipment["tracking_number"]
    record["delivery_status"] = new_status
    record["events"].append(event)
    record["updated_at"] = timestamp

    if new_status == "delivered":
        record["delivery_date"] = timestamp
    else:
        record["delivery_date"] = None

    DELIVERY_DIR.mkdir(parents=True, exist_ok=True)

    record_path = DELIVERY_DIR / f"order_{order_id}.json"

    with record_path.open("w", encoding="utf-8") as file:
        json.dump(record, file, indent=4)

    print("\nDELIVERY EVENT SAVED")
    print("-" * 60)
    print("Order ID        :", order_id)
    print("Delivery Status :", new_status)
    print("Carrier         :", shipment["carrier"])
    print("Tracking Number :", shipment["tracking_number"])
    print("Events Recorded :", len(record["events"]))
    print("Saved To        :", record_path)

    print("\nNOTE: This is a simulated local delivery record.")
    print("No real carrier tracking was queried.")
    print("WooCommerce order was not modified.")
    print("=" * 60)


if __name__ == "__main__":
    record_delivery_event("TEST-484")
