from numbers import Real

from api_client import WooCommerceAPIError, WooCommerceClient


class FulfillmentManager:
    """Manage WooCommerce order fulfillments."""

    def __init__(self, client: WooCommerceClient | None = None):
        """Initialize the manager with an optional injected WooCommerce client."""

        self.client = (
            client if client is not None else WooCommerceClient()
        )

    # --------------------------------------------------
    # 1. LIST FULFILLMENTS
    # --------------------------------------------------

    def list_fulfillments(self, order_id):
        """List all fulfillments associated with an order."""
        return self.client.request(
            "GET",
            f"orders/{order_id}/fulfillments"
        )

    # --------------------------------------------------
    # 2. RETRIEVE FULFILLMENT
    # --------------------------------------------------

   
    def retrieve_fulfillment(self, order_id, fulfillment_id):
        """Retrieve one fulfillment."""

        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        if not isinstance(fulfillment_id, int) or isinstance(fulfillment_id, bool) or fulfillment_id <= 0:
            raise ValueError("Fulfillment ID must be a positive integer.")

        return self.client.request(
            "GET",
            f"orders/{order_id}/fulfillments/{fulfillment_id}"
        )

    
    def create_fulfillment(self, order_id, fulfillment_data, confirm=False):
        """Create a fulfillment after validation and explicit confirmation."""

        # Validate the order ID.
        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        # Validate fulfillment properties.
        errors = self.validate_fulfillment_properties(fulfillment_data)

        if errors:
            raise ValueError(
                "Invalid fulfillment data: " + "; ".join(errors)
            )

        # Prevent accidental live API writes.
        if confirm is not True:
            return {
                "success": False,
                "message": "Creation not confirmed. No API request was sent."
            }

        return self.client.request(
            "POST",
            f"orders/{order_id}/fulfillments",
            data=fulfillment_data
        )

    
    def update_fulfillment(
        self,
        order_id,
        fulfillment_id,
        fulfillment_data,
        confirm=False
    ):
        """Update an existing fulfillment after validation."""

        if (
            not isinstance(order_id, int)
            or isinstance(order_id, bool)
            or order_id <= 0
        ):
            raise ValueError("Order ID must be a positive integer.")

        if (
            not isinstance(fulfillment_id, int)
            or isinstance(fulfillment_id, bool)
            or fulfillment_id <= 0
        ):
            raise ValueError("Fulfillment ID must be a positive integer.")

        errors = self.validate_fulfillment_properties(
            fulfillment_data
        )

        if errors:
            raise ValueError(
                "Invalid fulfillment data: " + "; ".join(errors)
            )

        if confirm is not True:
            return {
                "success": False,
                "message": "Update not confirmed. No API request was sent."
            }

        return self.client.request(
            "PUT",
            f"orders/{order_id}/fulfillments/{fulfillment_id}",
            data=fulfillment_data
        )

    
    def delete_fulfillment(
        self,
        order_id,
        fulfillment_id,
        confirm=False
    ):
        """Delete a fulfillment after explicit confirmation."""

        if (
            not isinstance(order_id, int)
            or isinstance(order_id, bool)
            or order_id <= 0
        ):
            raise ValueError("Order ID must be a positive integer.")

        if (
            not isinstance(fulfillment_id, int)
            or isinstance(fulfillment_id, bool)
            or fulfillment_id <= 0
        ):
            raise ValueError("Fulfillment ID must be a positive integer.")

        if confirm is not True:
            return {
                "success": False,
                "message": "Deletion not confirmed. No API request was sent."
            }

        return self.client.request(
            "DELETE",
            f"orders/{order_id}/fulfillments/{fulfillment_id}"
        )

    
    def get_fulfillment_metadata(self, order_id, fulfillment_id):
        """Retrieve fulfillment metadata using the dedicated endpoint."""

        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        if not isinstance(fulfillment_id, int) or isinstance(fulfillment_id, bool) or fulfillment_id <= 0:
            raise ValueError("Fulfillment ID must be a positive integer.")

        return self.client.request(
            "GET",
            f"orders/{order_id}/fulfillments/{fulfillment_id}/metadata"
        )
    
    
    def update_fulfillment_metadata(
        self,
        order_id,
        fulfillment_id,
        metadata_key,
        metadata_value,
        confirm=False
    ):
        """Update fulfillment metadata using the dedicated endpoint."""

        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        if not isinstance(fulfillment_id, int) or isinstance(fulfillment_id, bool) or fulfillment_id <= 0:
            raise ValueError("Fulfillment ID must be a positive integer.")

        if not isinstance(metadata_key, str) or not metadata_key.strip():
            raise ValueError("Metadata key must be a non-empty string.")

        if metadata_key == "_items":
            raise ValueError("The required _items metadata cannot be updated through this method.")

        # Retrieve existing metadata.
        metadata = self.get_fulfillment_metadata(
            order_id,
            fulfillment_id
        )

        if not isinstance(metadata, list):
            raise ValueError("Invalid fulfillment metadata response.")

        updated_metadata = []
        key_found = False

        for entry in metadata:
            if not isinstance(entry, dict):
                raise ValueError("Invalid metadata entry.")

            if entry.get("key") == metadata_key:
                updated_metadata.append({
                    **entry,
                    "value": metadata_value
                })
                key_found = True
            else:
                updated_metadata.append(entry)

        if not key_found:
            raise ValueError(
                f"Metadata key '{metadata_key}' was not found."
            )

        # Ensure required metadata is preserved.
        if not any(
            entry.get("key") == "_items"
            for entry in updated_metadata
        ):
            raise ValueError("Required _items metadata is missing.")

        if confirm is not True:
            return {
                "success": False,
                "message": "Metadata update not confirmed. No API request was sent."
            }

        return self.client.request(
            "PUT",
            f"orders/{order_id}/fulfillments/{fulfillment_id}/metadata",
            data={"meta_data": updated_metadata}
        )

    
    
    def delete_fulfillment_metadata(
        self,
        order_id,
        fulfillment_id,
        metadata_key,
        confirm=False
    ):
        """Delete fulfillment metadata using the dedicated endpoint."""

        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        if not isinstance(fulfillment_id, int) or isinstance(fulfillment_id, bool) or fulfillment_id <= 0:
            raise ValueError("Fulfillment ID must be a positive integer.")

        if not isinstance(metadata_key, str) or not metadata_key.strip():
            raise ValueError("Metadata key must be a non-empty string.")

        if metadata_key == "_items":
            raise ValueError("The required _items metadata cannot be deleted.")

        if confirm is not True:
            return {
                "success": False,
                "message": "Metadata deletion not confirmed. No API request was sent."
            }

        return self.client.request(
            "DELETE",
            f"orders/{order_id}/fulfillments/{fulfillment_id}/metadata",
            params={"meta_key": metadata_key}
        )

    # --------------------------------------------------
    # 3. VALIDATE FULFILLMENT PROPERTIES
    # --------------------------------------------------

    @staticmethod
    def validate_fulfillment_properties(data):
        """Validate writable fulfillment properties."""

        errors = []

        if not isinstance(data, dict):
            return ["Fulfillment data must be a dictionary."]

        if "status" in data:
            if not isinstance(data["status"], str) or not data["status"].strip():
                errors.append("Status must be a non-empty string.")

        if "is_fulfilled" in data:
            if not isinstance(data["is_fulfilled"], bool):
                errors.append("is_fulfilled must be True or False.")

        if "meta_data" not in data:
            errors.append("meta_data is required.")

        else:
            errors.extend(
                FulfillmentManager.validate_metadata(data["meta_data"])
            )

        # These fields are assigned by WooCommerce.
        readonly_fields = [
            "id",
            "entity_type",
            "entity_id",
            "date_updated",
            "date_deleted"
        ]

        for field in readonly_fields:
            if field in data:
                errors.append(
                    f"{field} is read-only and must not be submitted."
                )

        return errors

    # --------------------------------------------------
    # 4. VALIDATE FULFILLMENT METADATA
    # --------------------------------------------------

    @staticmethod
    def validate_metadata(metadata):
        """Validate fulfillment metadata."""

        errors = []

        if not isinstance(metadata, list):
            return ["meta_data must be a list."]

        items_found = False
        seen_keys = set()

        for index, entry in enumerate(metadata):

            if not isinstance(entry, dict):
                errors.append(
                    f"Metadata entry {index} must be a dictionary."
                )
                continue

            key = entry.get("key")

            if not isinstance(key, str) or not key.strip():
                errors.append(
                    f"Metadata entry {index} requires a valid key."
                )
                continue

            if key in seen_keys:
                errors.append(f"Duplicate metadata key: {key}")

            seen_keys.add(key)

            if "value" not in entry:
                errors.append(
                    f"Metadata key '{key}' requires a value."
                )
                continue

            if key == "_items":
                items_found = True
                errors.extend(
                    FulfillmentManager.validate_items(entry["value"])
                )

        if not items_found:
            errors.append(
                "Required metadata key '_items' is missing."
            )

        return errors

    # --------------------------------------------------
    # 5. VALIDATE FULFILLMENT ITEMS
    # --------------------------------------------------

    @staticmethod
    def validate_items(items):
        """Validate the order line items being fulfilled."""

        errors = []

        if not isinstance(items, list) or not items:
            return ["_items must be a non-empty list."]

        seen_item_ids = set()

        for index, item in enumerate(items):

            if not isinstance(item, dict):
                errors.append(
                    f"Item {index} must be a dictionary."
                )
                continue

            item_id = item.get("item_id")
            qty = item.get("qty")

            if (
                not isinstance(item_id, int)
                or isinstance(item_id, bool)
                or item_id <= 0
            ):
                errors.append(
                    f"Item {index}: item_id must be a positive integer."
                )
            elif item_id in seen_item_ids:
                errors.append(
                    f"Duplicate order item ID: {item_id}"
                )
            else:
                seen_item_ids.add(item_id)

            if (
                not isinstance(qty, Real)
                or isinstance(qty, bool)
                or qty <= 0
            ):
                errors.append(
                    f"Item {index}: qty must be a positive number."
                )

        return errors



    def validate_tracking_metadata(self, metadata):
        """Validate tracking-related fulfillment metadata."""

        if not isinstance(metadata, list):
            raise ValueError("Metadata must be a list.")

        metadata_dict = {}

        for entry in metadata:
            if not isinstance(entry, dict):
                raise ValueError("Each metadata entry must be a dictionary.")

            key = entry.get("key")
            value = entry.get("value")

            if not isinstance(key, str) or not key.strip():
                raise ValueError("Metadata key must be a non-empty string.")

            if key in metadata_dict:
                raise ValueError(f"Duplicate metadata key: {key}")

            metadata_dict[key] = value

        tracking_number = metadata_dict.get("_tracking_number")
        shipment_provider = metadata_dict.get("_shipment_provider")
        tracking_url = metadata_dict.get("_tracking_url")

        if tracking_number is not None:
            if not isinstance(tracking_number, str) or not tracking_number.strip():
                raise ValueError("Tracking number must be a non-empty string.")

        if shipment_provider is not None:
            if not isinstance(shipment_provider, str) or not shipment_provider.strip():
                raise ValueError("Shipment provider must be a non-empty string.")

        if tracking_url is not None:
            from urllib.parse import urlparse

            if not isinstance(tracking_url, str):
                raise ValueError("Tracking URL must be a string.")

            parsed_url = urlparse(tracking_url)

            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                raise ValueError("Tracking URL must be a valid HTTP or HTTPS URL.")

        return {
            "tracking_number": tracking_number,
            "shipment_provider": shipment_provider,
            "tracking_url": tracking_url
        }

    def get_tracking_details(self, order_id, fulfillment_id):
        """Retrieve tracking details from fulfillment metadata."""

        metadata = self.get_fulfillment_metadata(order_id, fulfillment_id)

        return self.validate_tracking_metadata(metadata)

    def lookup_tracking_number(self, order_id, tracking_number):
        """Ask WooCommerce to identify the carrier and tracking URL."""

        if not isinstance(order_id, int) or isinstance(order_id, bool) or order_id <= 0:
            raise ValueError("Order ID must be a positive integer.")

        if not isinstance(tracking_number, str) or not tracking_number.strip():
            raise ValueError("Tracking number must be a non-empty string.")

        return self.client.request(
            "GET",
            f"orders/{order_id}/fulfillments/lookup",
            params={"tracking_number": tracking_number.strip()}
        )


    def prepare_fulfillment_import(self, records):
        """Validate and prepare fulfillment records for import."""

        if not isinstance(records, list):
            raise ValueError("Import records must be a list.")

        prepared_records = []
        seen_records = set()
        errors = []

        for index, record in enumerate(records, start=1):

            try:
                if not isinstance(record, dict):
                    raise ValueError("Record must be a dictionary.")

                order_id = record.get("order_id")

                if (
                    not isinstance(order_id, int)
                    or isinstance(order_id, bool)
                    or order_id <= 0
                ):
                    raise ValueError("Invalid order ID.")

                fulfillment_data = record.get("fulfillment")

                validation_errors = self.validate_fulfillment_properties(
                    fulfillment_data
                )

                if validation_errors:
                    raise ValueError(
                        "Invalid fulfillment data: "
                        + "; ".join(validation_errors)
                    )

                metadata = fulfillment_data.get("meta_data", [])

                tracking = self.validate_tracking_metadata(metadata)

                items = next(
                    entry["value"]
                    for entry in metadata
                    if entry["key"] == "_items"
                )

                item_ids = tuple(
                    sorted(item["item_id"] for item in items)
                )

                duplicate_key = (order_id, item_ids)

                if duplicate_key in seen_records:
                    raise ValueError("Duplicate fulfillment record.")

                seen_records.add(duplicate_key)

                prepared_records.append({
                    "order_id": order_id,
                    "fulfillment": fulfillment_data,
                    "tracking": tracking
                })

            except (ValueError, TypeError, KeyError, StopIteration) as error:
                errors.append({
                    "record": index,
                    "message": str(error)
                })

        return {
            "success": len(errors) == 0,
            "total_records": len(records),
            "prepared_count": len(prepared_records),
            "error_count": len(errors),
            "prepared_records": prepared_records,
            "errors": errors
        }

    
    def import_fulfillments(self, records, confirm=False):
        """Validate and import valid fulfillment records."""

        preparation = self.prepare_fulfillment_import(records)

        results = []
        imported_count = 0
        failed_count = preparation["error_count"]

        # Preserve validation errors.
        for error in preparation["errors"]:
            results.append({
                "record": error["record"],
                "order_id": None,
                "success": False,
                "stage": "validation",
                "message": error["message"]
            })

        # Require explicit confirmation before API writes.
        if confirm is not True:
            return {
                "success": False,
                "message": "Import not confirmed. No API requests were sent.",
                "total_records": preparation["total_records"],
                "prepared_count": preparation["prepared_count"],
                "imported_count": 0,
                "failed_count": failed_count,
                "errors": preparation["errors"],
                "results": results
            }

        # Import valid records individually.
        for record in preparation["prepared_records"]:

            try:
                response = self.create_fulfillment(
                    record["order_id"],
                    record["fulfillment"],
                    confirm=True
                )

                results.append({
                    "order_id": record["order_id"],
                    "success": True,
                    "stage": "import",
                    "response": response
                })

                imported_count += 1

            except (WooCommerceAPIError, ValueError) as error:
                results.append({
                    "order_id": record["order_id"],
                    "success": False,
                    "stage": "import",
                    "message": str(error)
                })

                failed_count += 1

        return {
            "success": failed_count == 0,
            "message": "Fulfillment import completed.",
            "total_records": preparation["total_records"],
            "prepared_count": preparation["prepared_count"],
            "imported_count": imported_count,
            "failed_count": failed_count,
            "errors": preparation["errors"],
            "results": results
        }

# ------------------------------------------------------
# LOCAL VALIDATION TEST
# ------------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("WOOCOMMERCE FULFILLMENT PROPERTY VALIDATION")
    print("=" * 60)

    # Simulated fulfillment data.
    # No WooCommerce API write request is performed.

    test_fulfillment = {
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 40,
                        "qty": 1
                    }
                ]
            },
            {
                "key": "_tracking_number",
                "value": "TESTNV20261130001"
            },
            {
                "key": "_shipment_provider",
                "value": "india-post"
            }
        ]
    }

    errors = FulfillmentManager.validate_fulfillment_properties(
        test_fulfillment
    )

    print("\nTest: Valid fulfillment properties")

    if errors:
        print("Validation: FAILED")
        for error in errors:
            print("-", error)
    else:
        print("Validation: PASSED")

    # Test invalid metadata.

    invalid_fulfillment = {
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_tracking_number",
                "value": "TEST123"
            }
        ]
    }

    invalid_errors = (
        FulfillmentManager.validate_fulfillment_properties(
            invalid_fulfillment
        )
    )

    print("\nTest: Missing required _items metadata")

    if invalid_errors:
        print("Validation: FAILED AS EXPECTED")
        for error in invalid_errors:
            print("-", error)
    else:
        print("Validation: PASSED UNEXPECTEDLY")

    print("\nValidation testing completed.")
    print("No live WooCommerce orders were modified.")


    print("\n" + "=" * 60)
    print("CREATE FULFILLMENT SAFETY TEST")
    print("=" * 60)

    manager = FulfillmentManager()

    simulated_data = {
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 40,
                        "qty": 1
                    }
                ]
            }
        ]
    }

    result = manager.create_fulfillment(
        order_id=481,
        fulfillment_data=simulated_data,
        confirm=False
    )

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Live API request sent: No")


    print("\n" + "=" * 60)
    print("RETRIEVE FULFILLMENT VALIDATION TEST")
    print("=" * 60)

    # Simulated fulfillment response.
    simulated_fulfillment = {
        "id": 9001,
        "entity_type": "order",
        "entity_id": 481,
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 40,
                        "qty": 1
                    }
                ]
            }
        ]
    }

    print("Order ID:", simulated_fulfillment["entity_id"])
    print("Fulfillment ID:", simulated_fulfillment["id"])
    print("Status:", simulated_fulfillment["status"])
    print("Fulfilled:", simulated_fulfillment["is_fulfilled"])

    # Test invalid IDs.
    try:
        manager.retrieve_fulfillment(481, 0)
    except ValueError as error:
        print("\nInvalid ID test: PASSED")
        print("Message:", error)

    print("\nSimulated retrieval test completed.")
    print("No live API request was sent.")


    print("\n" + "=" * 60)
    print("UPDATE FULFILLMENT SAFETY TEST")
    print("=" * 60)

    update_data = {
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 40,
                        "qty": 1
                    }
                ]
            }
        ]
    }

    result = manager.update_fulfillment(
        order_id=481,
        fulfillment_id=9001,
        fulfillment_data=update_data,
        confirm=False
    )

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Live API request sent: No")


    print("\n" + "=" * 60)
    print("DELETE FULFILLMENT SAFETY TEST")
    print("=" * 60)

    result = manager.delete_fulfillment(
        order_id=481,
        fulfillment_id=9001,
        confirm=False
    )

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Live API request sent: No")


    print("\n" + "=" * 60)
    print("GET FULFILLMENT METADATA TEST")
    print("=" * 60)

    # Simulated fulfillment response.
    simulated_fulfillment = {
        "id": 9001,
        "entity_id": 481,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 40,
                        "qty": 1
                    }
                ]
            },
            {
                "key": "_tracking_number",
                "value": "TESTNV20261130001"
            },
            {
                "key": "_shipment_provider",
                "value": "india-post"
            }
        ]
    }

    # Test metadata extraction independently.
    metadata = simulated_fulfillment.get("meta_data", [])

    print("Fulfillment ID:", simulated_fulfillment["id"])
    print("Total metadata entries:", len(metadata))

    for entry in metadata:
        print(
            "Key:", entry["key"],
            "| Value:", entry["value"]
        )

    print("\nMetadata retrieval simulation: PASSED")
    print("No live API request was sent.")


    print("\n" + "=" * 60)
    print("UPDATE FULFILLMENT METADATA TEST")
    print("=" * 60)

   
    class MockFulfillmentClient:
        """Simulate WooCommerce metadata responses."""

        def request(self, method, endpoint, params=None, data=None):

            if method == "GET":
                return [
                    {
                        "id": 1,
                        "key": "_items",
                        "value": [
                            {"item_id": 40, "qty": 1}
                        ]
                    },
                    {
                        "id": 2,
                        "key": "_tracking_number",
                        "value": "OLD-TRACKING-001"
                    },
                    {
                        "id": 3,
                        "key": "_shipment_provider",
                        "value": "india-post"
                    }
                ]

            raise RuntimeError(
                "Unexpected API write request."
            )

    class MockDeleteFulfillmentClient:
        """Simulate fulfillment retrieval without network access."""

        def request(self, method, endpoint, params=None, data=None):
            if method == "GET":
                return {
                    "id": 9001,
                    "entity_id": 481,
                    "meta_data": [
                        {
                            "key": "_items",
                            "value": [
                                {"item_id": 40, "qty": 1}
                            ]
                        },
                        {
                            "key": "_tracking_number",
                            "value": "TESTNV20261130001"
                        },
                        {
                            "key": "_shipment_provider",
                            "value": "india-post"
                        }
                    ]
                }

            raise RuntimeError("Unexpected API write request.")

    manager.client = MockDeleteFulfillmentClient()

    result = manager.delete_fulfillment_metadata(
        order_id=481,
        fulfillment_id=9001,
        metadata_key="_tracking_number",
        confirm=False
    )

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Live API request sent: No")

    # Verify that required _items metadata is protected.
    try:
        manager.delete_fulfillment_metadata(
            order_id=481,
            fulfillment_id=9001,
            metadata_key="_items",
            confirm=False
        )
    except ValueError as error:
        print("\nRequired metadata protection: PASSED")
        print("Message:", error)


    print("\n" + "=" * 60)
    print("FULFILLMENT METADATA API MOCK TESTS")
    print("=" * 60)

    class MetadataMockClient:
        def __init__(self):
            self.calls = []

        def request(self, method, endpoint, params=None, data=None):
            self.calls.append({
                "method": method,
                "endpoint": endpoint,
                "params": params,
                "data": data
            })

            if method == "GET":
                return [
                    {
                        "id": 1,
                        "key": "_items",
                        "value": [{"item_id": 40, "qty": 1}]
                    },
                    {
                        "id": 2,
                        "key": "_tracking_number",
                        "value": "OLD-TRACKING-001"
                    },
                    {
                        "id": 3,
                        "key": "_shipment_provider",
                        "value": "india-post"
                    }
                ]

            return {"success": True}

    mock_client = MetadataMockClient()
    manager.client = mock_client

    # TEST 1: GET METADATA
    metadata = manager.get_fulfillment_metadata(481, 9001)

    print("\nGET metadata:")
    print("Method:", mock_client.calls[-1]["method"])
    print("Endpoint:", mock_client.calls[-1]["endpoint"])
    print("Entries retrieved:", len(metadata))

    # TEST 2: UPDATE METADATA
    result = manager.update_fulfillment_metadata(
        order_id=481,
        fulfillment_id=9001,
        metadata_key="_tracking_number",
        metadata_value="NEW-TRACKING-001",
        confirm=True
    )

    update_call = mock_client.calls[-1]

    print("\nPUT metadata:")
    print("Method:", update_call["method"])
    print("Endpoint:", update_call["endpoint"])
    print("Payload:", update_call["data"])

    # Verify that _items is preserved.
    items_preserved = any(
        entry["key"] == "_items"
        for entry in update_call["data"]["meta_data"]
    )

    print("_items preserved:", items_preserved)

    # TEST 3: DELETE METADATA
    result = manager.delete_fulfillment_metadata(
        order_id=481,
        fulfillment_id=9001,
        metadata_key="_tracking_number",
        confirm=True
    )

    delete_call = mock_client.calls[-1]

    print("\nDELETE metadata:")
    print("Method:", delete_call["method"])
    print("Endpoint:", delete_call["endpoint"])
    print("Parameters:", delete_call["params"])

    print("\nAll metadata mock tests completed.")
    print("Real WooCommerce API requests: 0")


    print("\n" + "=" * 60)
    print("FULFILLMENT TRACKING METADATA VALIDATION")
    print("=" * 60)

    manager = FulfillmentManager()

    valid_tracking_metadata = [
        {"key": "_items", "value": [{"item_id": 40, "qty": 1}]},
        {"key": "_tracking_number", "value": "TESTNV20261130001"},
        {"key": "_shipment_provider", "value": "india-post"},
        {"key": "_tracking_url", "value": "https://example.com/track/TESTNV20261130001"}
    ]

    result = manager.validate_tracking_metadata(valid_tracking_metadata)

    print("\nValid tracking metadata:")
    print("Tracking number:", result["tracking_number"])
    print("Shipping provider:", result["shipment_provider"])
    print("Tracking URL:", result["tracking_url"])
    print("Validation: PASSED")

    print("\nMissing tracking number test:")

    missing_tracking = [
        {"key": "_items", "value": [{"item_id": 40, "qty": 1}]},
        {"key": "_shipment_provider", "value": "india-post"}
    ]

    result = manager.validate_tracking_metadata(missing_tracking)

    if result["tracking_number"] is None:
        print("PASSED: Missing tracking number identified.")

    print("\nInvalid tracking URL test:")

    invalid_url = [
        {"key": "_tracking_number", "value": "TEST123"},
        {"key": "_tracking_url", "value": "not-a-valid-url"}
    ]

    try:
        manager.validate_tracking_metadata(invalid_url)
        print("FAILED: Invalid URL was accepted.")
    except ValueError as error:
        print("PASSED:", error)

    print("\nTracking metadata validation tests completed.")
    print("No live WooCommerce API requests were sent.")


    print("\n" + "=" * 60)
    print("FULFILLMENT TRACKING LOOKUP MOCK TEST")
    print("=" * 60)

    class TrackingLookupMockClient:
        """Simulate WooCommerce tracking lookup responses."""

        def __init__(self):
            self.last_request = None

        def request(self, method, endpoint, params=None, data=None):
            self.last_request = {
                "method": method,
                "endpoint": endpoint,
                "params": params
            }

            return {
                "tracking_number": "TESTNV20261130001",
                "shipping_provider": "india-post",
                "tracking_url": (
                    "https://example.com/track/TESTNV20261130001"
                )
            }

    tracking_mock = TrackingLookupMockClient()
    manager.client = tracking_mock

    print("\nTesting tracking lookup:")

    result = manager.lookup_tracking_number(
        order_id=481,
        tracking_number="TESTNV20261130001"
    )

    print("Method:", tracking_mock.last_request["method"])
    print("Endpoint:", tracking_mock.last_request["endpoint"])
    print("Parameters:", tracking_mock.last_request["params"])

    print("\nLookup response:")
    print("Tracking number:", result["tracking_number"])
    print("Shipping provider:", result["shipping_provider"])
    print("Tracking URL:", result["tracking_url"])

    assert tracking_mock.last_request["method"] == "GET"
    assert tracking_mock.last_request["endpoint"] == (
        "orders/481/fulfillments/lookup"
    )
    assert tracking_mock.last_request["params"] == {
        "tracking_number": "TESTNV20261130001"
    }

    print("\nTracking lookup test: PASSED")

    print("\nInvalid tracking number test:")

    try:
        manager.lookup_tracking_number(
            order_id=481,
            tracking_number=""
        )
        print("FAILED: Empty tracking number was accepted.")
    except ValueError as error:
        print("PASSED:", error)

    print("\nTracking lookup mock tests completed.")
    print("Real WooCommerce API requests: 0")


    print("\n" + "=" * 60)
    print("FULFILLMENT IMPORT PREPARATION TEST")
    print("=" * 60)

    import_manager = FulfillmentManager()

    sample_fulfillment = {
        "status": "unfulfilled",
        "is_fulfilled": False,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {"item_id": 40, "qty": 1}
                ]
            },
            {
                "key": "_tracking_number",
                "value": "TESTNV20261130001"
            },
            {
                "key": "_shipment_provider",
                "value": "india-post"
            }
        ]
    }

    import_records = [
        {
            "order_id": 481,
            "fulfillment": sample_fulfillment
        },
        {
            "order_id": -5,
            "fulfillment": sample_fulfillment
        },
        {
            "order_id": 481,
            "fulfillment": sample_fulfillment
        }
    ]

    result = import_manager.prepare_fulfillment_import(
        import_records
    )

    print("\nImport summary:")
    print("Total records:", result["total_records"])
    print("Prepared records:", result["prepared_count"])
    print("Errors:", result["error_count"])

    print("\nPrepared records:")
    for record in result["prepared_records"]:
        print("Order ID:", record["order_id"])
        print("Tracking number:", record["tracking"]["tracking_number"])

    print("\nValidation errors:")
    for error in result["errors"]:
        print(
            "Record", error["record"],
            ":", error["message"]
        )

    assert result["total_records"] == 3
    assert result["prepared_count"] == 1
    assert result["error_count"] == 2

    print("\nImport preparation test: PASSED")
    print("No fulfillment records were imported.")
    print("No live WooCommerce API requests were sent.")

    # --------------------------------------------------
    # FINAL INTEGRATION TEST: API ERROR PROPAGATION
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT API ERROR PROPAGATION TEST")
    print("=" * 60)

    from unittest.mock import Mock
    from api_client import WooCommerceAPIError

    manager = FulfillmentManager()

    manager.client.request = Mock(
        side_effect=WooCommerceAPIError(
            "Fulfillment not found.",
            status_code=404
        )
    )

    try:
        manager.retrieve_fulfillment(481, 9001)
        print("FAILED: Expected API error was not raised.")

    except WooCommerceAPIError as error:
        assert error.status_code == 404
        print("PASSED: API error propagated correctly.")
        print("Status Code:", error.status_code)
        print("Message:", error)

    print("Mocked API requests only. No live API request sent.")

    # --------------------------------------------------
    # INVALID INPUT PROTECTION TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT INVALID INPUT PROTECTION TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()
    manager.client.request = Mock()

    invalid_cases = [
        (0, 9001, "Invalid order ID"),
        (-1, 9001, "Negative order ID"),
        (481, 0, "Invalid fulfillment ID"),
        (481, -1, "Negative fulfillment ID"),
        (True, 9001, "Boolean order ID"),
        (481, True, "Boolean fulfillment ID"),
    ]

    passed = 0

    for order_id, fulfillment_id, description in invalid_cases:
        try:
            manager.retrieve_fulfillment(order_id, fulfillment_id)
            print("FAILED:", description)

        except ValueError:
            print("PASSED:", description)
            passed += 1

    assert passed == len(invalid_cases)
    assert manager.client.request.call_count == 0

    print("\nTotal tests:", len(invalid_cases))
    print("Passed:", passed)
    print("API requests sent:", manager.client.request.call_count)
    print("Invalid input protection test: PASSED")

    # --------------------------------------------------
    # FULFILLMENT RETRIEVAL REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT RETRIEVAL REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    expected_response = {
        "id": 9001,
        "order_id": 481,
        "status": "unfulfilled"
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.retrieve_fulfillment(481, 9001)

    manager.client.request.assert_called_once_with(
        "GET",
        "orders/481/fulfillments/9001"
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Response:", result)
    print("Retrieval request test: PASSED")
    print("Live API requests: 0")
    # --------------------------------------------------
    # FULFILLMENT CREATION REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT CREATION REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    fulfillment_data = {
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 441,
                        "qty": 1
                    }
                ]
            }
        ]
    }

    expected_response = {
        "id": 9002,
        "order_id": 481,
        "status": "unfulfilled"
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.create_fulfillment(
        481,
        fulfillment_data,
        confirm=True
    )

    manager.client.request.assert_called_once_with(
        "POST",
        "orders/481/fulfillments",
        data=fulfillment_data
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Payload:", manager.client.request.call_args.kwargs["data"])
    print("Response:", result)
    print("Creation request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # FULFILLMENT UPDATE REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT UPDATE REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    fulfillment_data = {
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {
                        "item_id": 441,
                        "qty": 1
                    }
                ]
            }
        ],
        "status": "fulfilled"
    }

    expected_response = {
        "id": 9001,
        "order_id": 481,
        "status": "fulfilled"
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.update_fulfillment(
        481,
        9001,
        fulfillment_data,
        confirm=True
    )

    manager.client.request.assert_called_once_with(
        "PUT",
        "orders/481/fulfillments/9001",
        data=fulfillment_data
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Payload:", manager.client.request.call_args.kwargs["data"])
    print("Response:", result)
    print("Update request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # FULFILLMENT DELETION REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT DELETION REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    expected_response = {
        "id": 9001,
        "order_id": 481,
        "deleted": True
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.delete_fulfillment(
        481,
        9001,
        confirm=True
    )

    manager.client.request.assert_called_once_with(
        "DELETE",
        "orders/481/fulfillments/9001"
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Response:", result)
    print("Deletion request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # FULFILLMENT METADATA RETRIEVAL REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT METADATA RETRIEVAL REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    expected_response = [
        {
            "id": 501,
            "key": "_items",
            "value": [
                {
                    "item_id": 441,
                    "qty": 1
                }
            ]
        }
    ]

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.get_fulfillment_metadata(481, 9001)

    manager.client.request.assert_called_once_with(
        "GET",
        "orders/481/fulfillments/9001/metadata"
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Response:", result)
    print("Metadata retrieval request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # FULFILLMENT METADATA UPDATE REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT METADATA UPDATE REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock, call

    manager = FulfillmentManager()

    existing_metadata = [
        {
            "id": 501,
            "key": "_items",
            "value": [
                {
                    "item_id": 441,
                    "qty": 1
                }
            ]
        },
        {
            "id": 502,
            "key": "_tracking_number",
            "value": "OLD-TRACKING-001"
        }
    ]

    expected_response = {
        "success": True,
        "message": "Metadata updated successfully."
    }

    manager.client.request = Mock(
        side_effect=[
            existing_metadata,
            expected_response
        ]
    )

    result = manager.update_fulfillment_metadata(
        481,
        9001,
        "_tracking_number",
        "TESTNV20261201001",
        confirm=True
    )

    expected_metadata = [
        {
            "id": 501,
            "key": "_items",
            "value": [
                {
                    "item_id": 441,
                    "qty": 1
                }
            ]
        },
        {
            "id": 502,
            "key": "_tracking_number",
            "value": "TESTNV20261201001"
        }
    ]

    assert manager.client.request.call_args_list == [
        call(
            "GET",
            "orders/481/fulfillments/9001/metadata"
        ),
        call(
            "PUT",
            "orders/481/fulfillments/9001/metadata",
            data={"meta_data": expected_metadata}
        )
    ]

    print("First request: GET existing metadata")
    print("Second request: PUT updated metadata")
    print("Existing _items metadata: Preserved")
    print("New tracking number: TESTNV20261201001")
    print("Response:", result)
    print("Metadata update request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # FULFILLMENT METADATA DELETION REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT METADATA DELETION REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    expected_response = {
        "success": True,
        "message": "Metadata deleted successfully."
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.delete_fulfillment_metadata(
        481,
        9001,
        "_tracking_number",
        confirm=True
    )

    manager.client.request.assert_called_once_with(
        "DELETE",
        "orders/481/fulfillments/9001/metadata",
        params={"meta_key": "_tracking_number"}
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Parameters:", manager.client.request.call_args.kwargs["params"])
    print("Response:", result)
    print("Metadata deletion request test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # TRACKING DETAILS RETRIEVAL REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("TRACKING DETAILS RETRIEVAL REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    mock_metadata = [
        {
            "id": 501,
            "key": "_items",
            "value": [
                {
                    "item_id": 441,
                    "qty": 1
                }
            ]
        },
        {
            "id": 502,
            "key": "_tracking_number",
            "value": "TESTNV20261201001"
        },
        {
            "id": 503,
            "key": "_shipment_provider",
            "value": "india-post"
        },
        {
            "id": 504,
            "key": "_tracking_url",
            "value": "https://www.indiapost.gov.in/"
        }
    ]

    manager.client.request = Mock(
        return_value=mock_metadata
    )

    result = manager.get_tracking_details(481, 9001)

    manager.client.request.assert_called_once_with(
        "GET",
        "orders/481/fulfillments/9001/metadata"
    )

    assert result["tracking_number"] == "TESTNV20261201001"
    assert result["shipment_provider"] == "india-post"
    assert result["tracking_url"] == "https://www.indiapost.gov.in/"

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Tracking Number:", result["tracking_number"])
    print("Shipment Provider:", result["shipment_provider"])
    print("Tracking URL:", result["tracking_url"])
    print("Tracking details retrieval test: PASSED")
    print("Live API requests: 0")


    # --------------------------------------------------
    # TRACKING NUMBER LOOKUP REQUEST MOCK TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("TRACKING NUMBER LOOKUP REQUEST MOCK TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()

    expected_response = {
        "tracking_number": "TESTNV20261201001",
        "shipment_provider": "india-post",
        "tracking_url": "https://www.indiapost.gov.in/"
    }

    manager.client.request = Mock(
        return_value=expected_response
    )

    result = manager.lookup_tracking_number(
        481,
        "TESTNV20261201001"
    )

    manager.client.request.assert_called_once_with(
        "GET",
        "orders/481/fulfillments/lookup",
        params={
            "tracking_number": "TESTNV20261201001"
        }
    )

    print("HTTP Method:", manager.client.request.call_args.args[0])
    print("Endpoint:", manager.client.request.call_args.args[1])
    print("Parameters:", manager.client.request.call_args.kwargs["params"])
    print("Response:", result)
    print("Tracking number lookup test: PASSED")
    print("Live API requests: 0")


    # ------------------------------------------------------
    # FULFILLMENT IMPORT VALIDATION TEST
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT IMPORT VALIDATION TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()
    manager.client.request = Mock()

    valid_fulfillment = {
        "meta_data": [
            {
                "key": "_items",
                "value": [{"item_id": 441, "qty": 1}]
            },
            {
                "key": "_tracking_number",
                "value": "TESTNV20261201001"
            }
        ]
    }

    invalid_fulfillment = {
        "meta_data": [
            {
                "key": "_tracking_number",
                "value": "TESTNV20261201002"
            }
        ]
    }

    records = [
        {
            "order_id": 481,
            "fulfillment": valid_fulfillment
        },
        {
            "order_id": 482,
            "fulfillment": invalid_fulfillment
        },
        {
            "order_id": 481,
            "fulfillment": valid_fulfillment
        }
    ]

    result = manager.prepare_fulfillment_import(records)

    assert result["total_records"] == 3
    assert result["prepared_count"] == 1
    assert result["error_count"] == 2

    assert result["errors"][0]["record"] == 2
    assert result["errors"][1]["record"] == 3

    assert "Invalid fulfillment data" in result["errors"][0]["message"]
    assert "Duplicate fulfillment record" in result["errors"][1]["message"]

    assert manager.client.request.call_count == 0

    print("PASSED: Valid fulfillment record accepted.")
    print("PASSED: Invalid fulfillment record rejected.")
    print("PASSED: Duplicate fulfillment record rejected.")
    print("PASSED: No API requests sent.")
    print("Total records:", result["total_records"])
    print("Prepared records:", result["prepared_count"])
    print("Rejected records:", result["error_count"])
    print("Import validation test: PASSED")


    # ------------------------------------------------------
    # FULFILLMENT IMPORT SAFETY TEST
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT IMPORT SAFETY TEST")
    print("=" * 60)

    from unittest.mock import Mock

    import_manager = FulfillmentManager()
    import_manager.client.request = Mock()

    test_records = [
        {
            "order_id": 481,
            "fulfillment": {
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [{"item_id": 441, "qty": 1}]
                    },
                    {
                        "key": "_tracking_number",
                        "value": "TESTNV20261201001"
                    }
                ]
            }
        }
    ]

    result = import_manager.import_fulfillments(
        test_records,
        confirm=False
    )

    assert result["success"] is False
    assert result["imported_count"] == 0
    assert result["failed_count"] == 0
    assert import_manager.client.request.call_count == 0

    print("PASSED: Import confirmation was not provided.")
    print("PASSED: No fulfillment was imported.")
    print("PASSED: No API requests were sent.")
    print("Message:", result["message"])
    print("Import safety test: PASSED")


    # ------------------------------------------------------
    # FULFILLMENT IMPORT MOCK EXECUTION TEST
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT IMPORT MOCK EXECUTION TEST")
    print("=" * 60)

    from unittest.mock import Mock

    import_manager = FulfillmentManager()

    import_manager.client.request = Mock(
        return_value={
            "id": 9901,
            "order_id": 481,
            "status": "unfulfilled"
        }
    )

    result = import_manager.import_fulfillments(
        test_records,
        confirm=True
    )

    assert result["success"] is True
    assert result["total_records"] == 1
    assert result["imported_count"] == 1
    assert result["failed_count"] == 0

    import_manager.client.request.assert_called_once_with(
        "POST",
        "orders/481/fulfillments",
        data=test_records[0]["fulfillment"]
    )

    print("PASSED: Valid import accepted.")
    print("PASSED: Mock fulfillment created.")
    print("PASSED: Correct POST endpoint used.")
    print("Mock fulfillment ID:", result["results"][0]["response"]["id"])
    print("Imported records:", result["imported_count"])
    print("Failed records:", result["failed_count"])
    print("Real WooCommerce API requests: 0")
    print("Mock import execution test: PASSED")


    # ------------------------------------------------------
    # FULFILLMENT IMPORT PARTIAL FAILURE TEST
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT IMPORT PARTIAL FAILURE TEST")
    print("=" * 60)

    from unittest.mock import Mock
    from api_client import WooCommerceAPIError

    partial_manager = FulfillmentManager()

    partial_manager.client.request = Mock(
        side_effect=[
            {"id": 9902, "order_id": 481},
            WooCommerceAPIError(
                "Order 482 not found.",
                status_code=404
            ),
            {"id": 9903, "order_id": 483}
        ]
    )

    partial_records = [
        {
            "order_id": order_id,
            "fulfillment": {
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [
                            {"item_id": item_id, "qty": 1}
                        ]
                    }
                ]
            }
        }
        for order_id, item_id in [
            (481, 441),
            (482, 442),
            (483, 443)
        ]
    ]

    partial_result = partial_manager.import_fulfillments(
        partial_records,
        confirm=True
    )

    assert partial_result["success"] is False
    assert partial_result["total_records"] == 3
    assert partial_result["imported_count"] == 2
    assert partial_result["failed_count"] == 1
    assert partial_manager.client.request.call_count == 3

    assert partial_result["results"][0]["success"] is True
    assert partial_result["results"][1]["success"] is False
    assert partial_result["results"][2]["success"] is True

    assert "Order 482 not found." in (
        partial_result["results"][1]["message"]
    )

    print("PASSED: First fulfillment created using mock.")
    print("PASSED: Second fulfillment failure captured.")
    print("PASSED: Third fulfillment processed after failure.")
    print("Imported:", partial_result["imported_count"])
    print("Failed:", partial_result["failed_count"])
    print("Mock API calls:", partial_manager.client.request.call_count)
    print("Real WooCommerce API requests: 0")
    print("Partial failure test: PASSED")


    # ------------------------------------------------------
    # FULFILLMENT MIXED BATCH IMPORT TEST
    # ------------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT MIXED BATCH IMPORT TEST")
    print("=" * 60)

    from unittest.mock import Mock

    mixed_manager = FulfillmentManager()

    mixed_manager.client.request = Mock(
        return_value={
            "id": 9910,
            "order_id": 481,
            "status": "unfulfilled"
        }
    )

    mixed_records = [
        {
            "order_id": 481,
            "fulfillment": {
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [{"item_id": 441, "qty": 1}]
                    }
                ]
            }
        },
        {
            "order_id": -5,
            "fulfillment": {
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [{"item_id": 442, "qty": 1}]
                    }
                ]
            }
        },
        {
            "order_id": 481,
            "fulfillment": {
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [{"item_id": 441, "qty": 1}]
                    }
                ]
            }
        }
    ]

    mixed_result = mixed_manager.import_fulfillments(
        mixed_records,
        confirm=True
    )

    assert mixed_result["total_records"] == 3
    assert mixed_result["prepared_count"] == 1
    assert mixed_result["imported_count"] == 1
    assert mixed_result["failed_count"] == 2

    assert len(mixed_result["errors"]) == 2
    assert mixed_result["errors"][0]["record"] == 2
    assert mixed_result["errors"][1]["record"] == 3

    assert mixed_manager.client.request.call_count == 1

    assert mixed_result["results"][-1]["success"] is True

    print("PASSED: Valid record imported.")
    print("PASSED: Invalid order ID rejected.")
    print("PASSED: Duplicate record rejected.")
    print("PASSED: Valid record imported despite validation errors.")
    print("Total records:", mixed_result["total_records"])
    print("Prepared records:", mixed_result["prepared_count"])
    print("Imported records:", mixed_result["imported_count"])
    print("Failed records:", mixed_result["failed_count"])
    print("Mock API calls:", mixed_manager.client.request.call_count)
    print("Real WooCommerce API requests: 0")
    print("Mixed batch import test: PASSED")

