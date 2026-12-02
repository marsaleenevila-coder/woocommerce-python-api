import json
from pathlib import Path
from datetime import datetime, timezone

from shipment import (
    validate_packing_record,
    validate_shipment_record
)

from delivery import validate_delivery_record

PACKING_DIR = Path("packing_records")
SHIPMENT_DIR = Path("shipment_records")
DELIVERY_DIR = Path("delivery_records")


def load_json(path):
    if not path.exists():
        print(f"ERROR: Record not found: {path}")
        return None

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        print(f"ERROR: Unable to read: {path}")
        return None


def check_completion_eligibility(order_id, order):
    errors = []

    if (
        isinstance(order_id, bool)
        or not isinstance(order_id, (int, str))
        or (
            isinstance(order_id, int)
            and order_id <= 0
        )
        or (
            isinstance(order_id, str)
            and not order_id.strip()
        )
    ):
        print("ERROR: Invalid order ID.")
        return False

    if not isinstance(order, dict):
        print("ERROR: Invalid order data. Expected a dictionary.")
        return False

    if order.get("id") != order_id:
        print("ERROR: Order ID does not match.")
        return False

    print("=" * 60)
    print("NOREVIA TECHNOLOGIES - ORDER COMPLETION VALIDATION")
    print("=" * 60)

    print("Order ID:", order_id)

    # 1. Verify payment and order status
    if order.get("status") != "processing":
        errors.append(
            f"Order status must be processing. "
            f"Current status: {order.get('status')}"
        )

    if not order.get("date_paid"):
        errors.append("Payment has not been confirmed.")

    # 2. Verify packing record
    packing = load_json(
        PACKING_DIR / f"order_{order_id}.json"
    )

    if packing is None:
        errors.append("Packing record is missing.")
    else:
        packing_errors = validate_packing_record(
            packing,
            order_id
        )

        if packing_errors:
            errors.append("Packing record validation failed.")

            for error in packing_errors:
                errors.append(f"Packing: {error}")

    # 3. Verify shipment record
    shipment = load_json(
        SHIPMENT_DIR / f"order_{order_id}.json"
    )
        
    if shipment is None:
        errors.append("Shipment record is missing.")
    else:
        shipment_errors = validate_shipment_record(
            shipment,
            order_id
        )

        if shipment_errors:
            errors.append("Shipment record validation failed.")

            for error in shipment_errors:
                errors.append(f"Shipment: {error}")


    # 4. Verify delivery record
    delivery = load_json(
        DELIVERY_DIR / f"order_{order_id}.json"
    )
    
    if delivery is None:
        errors.append("Delivery record is missing.")
    else:
        delivery_errors = validate_delivery_record(
            delivery,
            order_id
        )

        if delivery_errors:
            errors.append("Delivery record validation failed.")

            for error in delivery_errors:
                errors.append(f"Delivery: {error}")

        if delivery.get("delivery_status") != "delivered":
            errors.append("Delivery has not been confirmed.")

        events = delivery.get("events", [])

        if not isinstance(events, list) or not any(
            isinstance(event, dict)
            and event.get("status") == "delivered"
            for event in events
        ):
            errors.append("Delivered event is missing from history.")


    print("\nCOMPLETION VALIDATION RESULTS")
    print("-" * 60)

    if errors:
        print("COMPLETION ELIGIBILITY: BLOCKED")

        for index, error in enumerate(errors, start=1):
            print(f"{index}. {error}")

        return False

    print("COMPLETION ELIGIBILITY: PASSED")
    print("All required records are present and valid.")

    return True


def create_completion_audit(order_id, order):
    completion_dir = Path("completion_records")
    completion_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).isoformat()

    audit = {
        "order_id": order_id,
        "completion_result": "completed",
        "previous_order_status": order.get("status"),
        "simulated_new_order_status": "completed",
        "payment_verification": "simulated_only",
        "packing_verified": True,
        "shipment_verified": True,
        "delivery_verified": True,
        "completion_timestamp": timestamp,
        "woocommerce_order_updated": False,
        "environment": "local_simulation",
        "note": (
            "Local completion audit only. "
            "No WooCommerce order was modified."
        )
    }

    audit_path = completion_dir / f"order_{order_id}.json"

    if audit_path.exists():
        print("\nERROR: Completion audit already exists.")
        print("Existing audit will not be overwritten.")
        return None

    with audit_path.open("x", encoding="utf-8") as file:
        json.dump(audit, file, indent=4)
        
    print("\nCOMPLETION AUDIT CREATED")
    print("-" * 60)
    print("Order ID:", order_id)
    print("Completion result:", audit["completion_result"])
    print("Completion timestamp:", timestamp)
    print("WooCommerce updated:", audit["woocommerce_order_updated"])
    print("Audit file:", audit_path)

    return audit


if __name__ == "__main__":
    # Simulated order for testing only.
    simulated_order = {
        "id": "TEST-484",
        "status": "processing",
        "payment_method": "cod",
        "date_paid": "SIMULATED-PAYMENT-CONFIRMATION"
    }

    eligible = check_completion_eligibility(
        "TEST-484",
        simulated_order
    )

    if eligible:
        audit = create_completion_audit(
            "TEST-484",
            simulated_order
        )

        if audit is not None:
            print("\nFINAL RESULT: COMPLETION AUDIT SAVED")
        else:
            print("\nFINAL RESULT: EXISTING AUDIT PRESERVED")
