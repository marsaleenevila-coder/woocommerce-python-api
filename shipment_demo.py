import json
from pathlib import Path

from shipment import check_shipment_eligibility, save_shipment

ORDER_ID = "TEST-484"

print("=" * 60)
print("NOREVIA TECHNOLOGIES - SIMULATED SHIPMENT TEST")
print("=" * 60)

# Simulated order: no WooCommerce update is performed.
simulated_order = {
    "id": ORDER_ID,
    "status": "processing",
    "payment_method": "cod",
    "payment_method_title": "Cash on delivery"
}

# Reuse the completed local packing record.
packing_path = Path("packing_records/order_484.json")

if not packing_path.exists():
    print("ERROR: Completed packing record not found.")
    raise SystemExit(1)

with packing_path.open("r", encoding="utf-8") as file:
    packing_record = json.load(file)

print("\nSIMULATED ORDER")
print("----------------")
print("Order ID:", ORDER_ID)
print("Order Status:", simulated_order["status"])
print("Packing Status:", packing_record.get("packing_status"))

# Validate shipment eligibility.
errors = check_shipment_eligibility(
    ORDER_ID,
    simulated_order,
    packing_record
)

print("\nSHIPMENT ELIGIBILITY")
print("--------------------")

if errors:
    print("BLOCKED")

    for error in errors:
        print("[BLOCKED]", error)

    raise SystemExit(1)

print("PASSED")
print("All physical products are packed.")
print("Simulated order status is processing.")

# Save a separate simulated tracking record.
print("\nTRACKING DETAILS")
print("----------------")
save_shipment(ORDER_ID, simulated_order)

print("\nSIMULATED SHIPMENT TEST COMPLETED")
print("Actual WooCommerce Order #484 was not modified.")
