import json
from pathlib import Path
from datetime import datetime, timezone

from api_client import WooCommerceClient


RECORDS_DIR = Path("packing_records")


def get_physical_items(client, order):
    physical_items = []

    for item in order.get("line_items", []):
        product_id = item.get("product_id")

        product = client.request(
            "GET",
            f"products/{product_id}"
        )

        if product.get("virtual") or product.get("downloadable"):
            continue

        physical_items.append({
            "line_item_id": item["id"],
            "product_id": product_id,
            "name": item["name"],
            "sku": product.get("sku", ""),
            "ordered_quantity": item["quantity"]
        })

    return physical_items


def load_record(record_path):
    if record_path.exists():
        with record_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    return None


def save_record(record_path, record):
    record_path.parent.mkdir(parents=True, exist_ok=True)

    with record_path.open("w", encoding="utf-8") as file:
        json.dump(record, file, indent=4)


def confirm_packing(order_id):
    client = WooCommerceClient()

    print("=" * 60)
    print("NOREVIA TECHNOLOGIES - PACKING CONFIRMATION")
    print("=" * 60)

    try:
        order = client.request("GET", f"orders/{order_id}")
        physical_items = get_physical_items(client, order)
    except Exception as error:
        print("ERROR: Unable to retrieve order or products.")
        print(error)
        return

    if not physical_items:
        print("No physical products found in this order.")
        return

    record_path = RECORDS_DIR / f"order_{order_id}.json"
    record = load_record(record_path)

    if record is None:
        record = {
            "order_id": order_id,
            "packing_status": "pending",
            "items": {},
            "created_at": datetime.now(timezone.utc).isoformat()
        }

    print(f"\nOrder ID     : #{order_id}")
    print(f"Order Status : {order.get('status')}")
    print(f"Payment      : {order.get('payment_method_title')}")
    print("\nPHYSICAL PRODUCTS")
    print("-" * 60)

    for item in physical_items:
        item_key = str(item["line_item_id"])

        previous = record["items"].get(item_key, {})
        previous_quantity = previous.get("packed_quantity", 0)

        print(f"\nProduct     : {item['name']}")
        print(f"Product ID  : {item['product_id']}")
        print(f"SKU         : {item['sku'] or 'N/A'}")
        print(f"Ordered     : {item['ordered_quantity']}")
        print(f"Previously packed: {previous_quantity}")

        while True:
            entered = input(
                "Enter total quantity packed "
                f"(0-{item['ordered_quantity']}, "
                "Enter to keep previous): "
            ).strip()

            if entered == "":
                packed_quantity = previous_quantity
                break

            try:
                packed_quantity = int(entered)

                if not 0 <= packed_quantity <= item["ordered_quantity"]:
                    print("Invalid quantity. Please try again.")
                    continue

                break

            except ValueError:
                print("Enter a valid whole number.")

        record["items"][item_key] = {
            **item,
            "packed_quantity": packed_quantity,
            "item_status": (
                "packed"
                if packed_quantity == item["ordered_quantity"]
                else "partial"
                if packed_quantity > 0
                else "pending"
            ),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

    total_ordered = sum(
        item["ordered_quantity"] for item in physical_items
    )

    total_packed = sum(
        record["items"][str(item["line_item_id"])]["packed_quantity"]
        for item in physical_items
    )

    if total_packed == 0:
        packing_status = "pending"
    elif total_packed == total_ordered:
        packing_status = "completed"
    else:
        packing_status = "partial"

    record["packing_status"] = packing_status
    record["total_ordered"] = total_ordered
    record["total_packed"] = total_packed
    record["updated_at"] = datetime.now(timezone.utc).isoformat()

    save_record(record_path, record)

    print("\n" + "=" * 60)
    print("PACKING CONFIRMATION SUMMARY")
    print("=" * 60)

    print(f"Total units ordered : {total_ordered}")
    print(f"Total units packed  : {total_packed}")
    print(f"Remaining units     : {total_ordered - total_packed}")
    print(f"Packing status      : {packing_status.upper()}")
    print(f"Record saved        : {record_path}")

    print("\nIMPORTANT")
    print("This is a local packing record only.")
    print("WooCommerce order status was not changed.")
    print("Dispatch authorization was not granted.")
    print("=" * 60)


if __name__ == "__main__":
    confirm_packing(484)
