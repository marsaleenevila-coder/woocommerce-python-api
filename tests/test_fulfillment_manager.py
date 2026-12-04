import pytest

from api_client import WooCommerceAPIError, WooCommerceClient
from fulfillments import FulfillmentManager


class MockWooCommerceClient:
    def __init__(self, responses=None, error=None):
        self.responses = list(responses or [])
        self.error = error
        self.calls = []

    def request(
        self,
        method,
        endpoint,
        params=None,
        data=None,
        return_metadata=False,
    ):
        self.calls.append({
            "method": method,
            "endpoint": endpoint,
            "params": params,
            "data": data,
            "return_metadata": return_metadata,
        })

        if self.error:
            raise self.error

        if not self.responses:
            raise AssertionError("No mock response available.")

        return self.responses.pop(0)


@pytest.fixture
def fulfillment_data():
    return {
        "status": "fulfilled",
        "is_fulfilled": True,
        "meta_data": [
            {
                "key": "_items",
                "value": [
                    {"item_id": 101, "qty": 2}
                ],
            }
        ],
    }


def test_manager_initializes_default_client():
    manager = FulfillmentManager()

    assert isinstance(manager.client, WooCommerceClient)


def test_manager_accepts_injected_client():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    assert manager.client is client


def test_list_fulfillments():
    expected = [{"id": 10}, {"id": 11}]
    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.list_fulfillments(25)

    assert result == expected
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "orders/25/fulfillments"


def test_retrieve_fulfillment():
    expected = {"id": 10, "status": "fulfilled"}
    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.retrieve_fulfillment(25, 10)

    assert result == expected
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10"
    )

def test_create_fulfillment_with_confirmation(fulfillment_data):
    expected = {"id": 10, "status": "fulfilled"}
    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.create_fulfillment(
        25,
        fulfillment_data,
        confirm=True,
    )

    assert result == expected
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["endpoint"] == "orders/25/fulfillments"
    assert client.calls[0]["data"] == fulfillment_data

def test_create_fulfillment_without_confirmation(fulfillment_data):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.create_fulfillment(
        25,
        fulfillment_data,
        confirm=False,
    )

    assert result["success"] is False
    assert "not confirmed" in result["message"].lower()
    assert client.calls == []


def test_update_fulfillment_with_confirmation(fulfillment_data):
    expected = {"id": 10, "status": "fulfilled"}
    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.update_fulfillment(
        25,
        10,
        fulfillment_data,
        confirm=True,
    )

    assert result == expected
    assert client.calls[0]["method"] == "PUT"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10"
    )
    assert client.calls[0]["data"] == fulfillment_data


def test_update_fulfillment_without_confirmation(fulfillment_data):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.update_fulfillment(
        25,
        10,
        fulfillment_data,
        confirm=False,
    )

    assert result["success"] is False
    assert "not confirmed" in result["message"].lower()
    assert client.calls == []


@pytest.mark.parametrize(
    ("order_id", "fulfillment_id"),
    [
        (0, 10),
        (25, 0),
        (-1, 10),
        (25, -1),
        (True, 10),
        (25, False),
    ],
)
def test_update_fulfillment_rejects_invalid_ids(
    fulfillment_data,
    order_id,
    fulfillment_id,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError):
        manager.update_fulfillment(
            order_id,
            fulfillment_id,
            fulfillment_data,
            confirm=True,
        )

    assert client.calls == []


def test_delete_fulfillment_with_confirmation():
    expected = {"deleted": True, "id": 10}
    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.delete_fulfillment(
        25,
        10,
        confirm=True,
    )

    assert result == expected
    assert client.calls[0]["method"] == "DELETE"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10"
    )


def test_delete_fulfillment_without_confirmation():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.delete_fulfillment(
        25,
        10,
        confirm=False,
    )

    assert result["success"] is False
    assert "not confirmed" in result["message"].lower()
    assert client.calls == []


@pytest.mark.parametrize(
    ("order_id", "fulfillment_id"),
    [
        (0, 10),
        (25, 0),
        (-1, 10),
        (25, -1),
        (True, 10),
        (25, False),
    ],
)
def test_delete_fulfillment_rejects_invalid_ids(
    order_id,
    fulfillment_id,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError):
        manager.delete_fulfillment(
            order_id,
            fulfillment_id,
            confirm=True,
        )

    assert client.calls == []


def test_get_fulfillment_metadata():
    expected = [
        {
            "key": "_items",
            "value": [{"item_id": 101, "qty": 2}],
        },
        {
            "key": "_tracking_number",
            "value": "TRACK123",
        },
    ]

    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.get_fulfillment_metadata(25, 10)

    assert result == expected
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10/metadata"
    )


def test_update_fulfillment_metadata_with_confirmation():
    existing_metadata = [
        {
            "key": "_items",
            "value": [{"item_id": 101, "qty": 2}],
        },
        {
            "key": "_tracking_number",
            "value": "OLD123",
        },
    ]

    expected = {"success": True}

    client = MockWooCommerceClient(
        responses=[existing_metadata, expected]
    )
    manager = FulfillmentManager(client=client)

    result = manager.update_fulfillment_metadata(
        25,
        10,
        "_tracking_number",
        "NEW123",
        confirm=True,
    )

    assert result == expected
    assert len(client.calls) == 2
    assert client.calls[0]["method"] == "GET"
    assert client.calls[1]["method"] == "PUT"

    updated_metadata = client.calls[1]["data"]["meta_data"]

    assert updated_metadata[0] == existing_metadata[0]
    assert updated_metadata[1]["value"] == "NEW123"


def test_update_fulfillment_metadata_without_confirmation():
    existing_metadata = [
        {
            "key": "_items",
            "value": [{"item_id": 101, "qty": 2}],
        },
        {
            "key": "_tracking_number",
            "value": "OLD123",
        },
    ]

    client = MockWooCommerceClient(responses=[existing_metadata])
    manager = FulfillmentManager(client=client)

    result = manager.update_fulfillment_metadata(
        25,
        10,
        "_tracking_number",
        "NEW123",
        confirm=False,
    )

    assert result["success"] is False
    assert "not confirmed" in result["message"].lower()
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"


def test_update_fulfillment_metadata_rejects_items_key():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError, match="_items"):
        manager.update_fulfillment_metadata(
            25,
            10,
            "_items",
            [{"item_id": 101, "qty": 2}],
            confirm=True,
        )

    assert client.calls == []


def test_delete_fulfillment_metadata_with_confirmation():
    client = MockWooCommerceClient(
        responses=[{"deleted": True}]
    )
    manager = FulfillmentManager(client=client)

    result = manager.delete_fulfillment_metadata(
        25,
        10,
        "_tracking_number",
        confirm=True,
    )

    assert result == {"deleted": True}
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "DELETE"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10/metadata"
    )
    assert client.calls[0]["params"] == {
        "meta_key": "_tracking_number"
    }


def test_delete_fulfillment_metadata_without_confirmation():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.delete_fulfillment_metadata(
        25,
        10,
        "_tracking_number",
        confirm=False,
    )

    assert result["success"] is False
    assert "not confirmed" in result["message"].lower()
    assert client.calls == []


def test_delete_fulfillment_metadata_rejects_items_key():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError, match="_items"):
        manager.delete_fulfillment_metadata(
            25,
            10,
            "_items",
            confirm=True,
        )

    assert client.calls == []


@pytest.mark.parametrize(
    ("order_id", "fulfillment_id", "metadata_key"),
    [
        (0, 10, "_tracking_number"),
        (25, 0, "_tracking_number"),
        (-1, 10, "_tracking_number"),
        (25, -1, "_tracking_number"),
        (True, 10, "_tracking_number"),
        (25, False, "_tracking_number"),
        (25, 10, ""),
        (25, 10, "   "),
        (25, 10, None),
    ],
)
def test_delete_fulfillment_metadata_rejects_invalid_input(
    order_id,
    fulfillment_id,
    metadata_key,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError):
        manager.delete_fulfillment_metadata(
            order_id,
            fulfillment_id,
            metadata_key,
            confirm=True,
        )

    assert client.calls == []


def test_get_tracking_details():
    metadata = [
        {
            "key": "_tracking_number",
            "value": "TRACK123",
        },
        {
            "key": "_shipment_provider",
            "value": "India Post",
        },
        {
            "key": "_tracking_url",
            "value": "https://example.com/track/TRACK123",
        },
    ]

    expected = {
        "tracking_number": "TRACK123",
        "shipment_provider": "India Post",
        "tracking_url": "https://example.com/track/TRACK123",
    }

    client = MockWooCommerceClient(responses=[metadata])
    manager = FulfillmentManager(client=client)

    result = manager.get_tracking_details(25, 10)

    assert result == expected
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/10/metadata"
    )


def test_lookup_tracking_number():
    expected = {
        "tracking_number": "TRACK123",
        "shipment_provider": "India Post",
        "tracking_url": "https://example.com/track/TRACK123",
    }

    client = MockWooCommerceClient(responses=[expected])
    manager = FulfillmentManager(client=client)

    result = manager.lookup_tracking_number(25, " TRACK123 ")

    assert result == expected
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments/lookup"
    )
    assert client.calls[0]["params"] == {
        "tracking_number": "TRACK123"
    }


@pytest.mark.parametrize(
    ("order_id", "tracking_number"),
    [
        (0, "TRACK123"),
        (-1, "TRACK123"),
        (True, "TRACK123"),
        (25, ""),
        (25, "   "),
        (25, None),
        (25, 12345),
    ],
)
def test_lookup_tracking_number_rejects_invalid_input(
    order_id,
    tracking_number,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    with pytest.raises(ValueError):
        manager.lookup_tracking_number(
            order_id,
            tracking_number,
        )

    assert client.calls == []


@pytest.fixture
def fulfillment_import_records():
    return [
        {
            "order_id": 25,
            "fulfillment": {
                "status": "fulfilled",
                "is_fulfilled": True,
                "meta_data": [
                    {
                        "key": "_items",
                        "value": [
                            {"item_id": 101, "qty": 2}
                        ],
                    },
                    {
                        "key": "_tracking_number",
                        "value": "TRACK123",
                    },
                    {
                        "key": "_shipment_provider",
                        "value": "India Post",
                    },
                    {
                        "key": "_tracking_url",
                        "value": "https://example.com/track/TRACK123",
                    },
                ],
            },
        }
    ]


def test_prepare_fulfillment_import_valid_records(
    fulfillment_import_records,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.prepare_fulfillment_import(
        fulfillment_import_records
    )

    assert result["success"] is True
    assert result["total_records"] == 1
    assert result["prepared_count"] == 1
    assert result["error_count"] == 0

    prepared = result["prepared_records"][0]

    assert prepared["order_id"] == 25
    assert prepared["tracking"]["tracking_number"] == "TRACK123"
    assert prepared["tracking"]["shipment_provider"] == "India Post"
    assert prepared["tracking"]["tracking_url"] == (
        "https://example.com/track/TRACK123"
    )

    assert client.calls == []


def test_prepare_fulfillment_import_rejects_invalid_record():
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.prepare_fulfillment_import([
        {
            "order_id": 0,
            "fulfillment": {},
        }
    ])

    assert result["success"] is False
    assert result["total_records"] == 1
    assert result["prepared_count"] == 0
    assert result["error_count"] == 1
    assert result["errors"][0]["record"] == 1
    assert "invalid order id" in (
        result["errors"][0]["message"].lower()
    )

    assert client.calls == []


def test_prepare_fulfillment_import_rejects_duplicate_records(
    fulfillment_import_records,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    records = (
        fulfillment_import_records
        + fulfillment_import_records
    )

    result = manager.prepare_fulfillment_import(records)

    assert result["success"] is False
    assert result["total_records"] == 2
    assert result["prepared_count"] == 1
    assert result["error_count"] == 1
    assert "duplicate fulfillment record" in (
        result["errors"][0]["message"].lower()
    )

    assert client.calls == []


def test_import_fulfillments_without_confirmation(
    fulfillment_import_records,
):
    client = MockWooCommerceClient()
    manager = FulfillmentManager(client=client)

    result = manager.import_fulfillments(
        fulfillment_import_records,
        confirm=False,
    )

    assert result["success"] is False
    assert result["total_records"] == 1
    assert result["prepared_count"] == 1
    assert result["imported_count"] == 0
    assert result["failed_count"] == 0
    assert "not confirmed" in result["message"].lower()

    # No API writes should occur.
    assert client.calls == []


def test_import_fulfillments_with_confirmation(
    fulfillment_import_records,
):
    expected_response = {
        "id": 501,
        "order_id": 25,
        "status": "fulfilled",
    }

    client = MockWooCommerceClient(
        responses=[expected_response]
    )
    manager = FulfillmentManager(client=client)

    result = manager.import_fulfillments(
        fulfillment_import_records,
        confirm=True,
    )

    assert result["success"] is True
    assert result["total_records"] == 1
    assert result["prepared_count"] == 1
    assert result["imported_count"] == 1
    assert result["failed_count"] == 0

    assert result["results"][0]["success"] is True
    assert result["results"][0]["stage"] == "import"
    assert result["results"][0]["response"] == expected_response

    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["endpoint"] == (
        "orders/25/fulfillments"
    )


def test_import_fulfillments_preserves_validation_errors(
    fulfillment_import_records,
):
    records = fulfillment_import_records + [
        {
            "order_id": 0,
            "fulfillment": {},
        }
    ]

    client = MockWooCommerceClient(
        responses=[{"id": 501, "order_id": 25}]
    )
    manager = FulfillmentManager(client=client)

    result = manager.import_fulfillments(
        records,
        confirm=True,
    )

    assert result["success"] is False
    assert result["total_records"] == 2
    assert result["prepared_count"] == 1
    assert result["imported_count"] == 1
    assert result["failed_count"] == 1

    assert len(result["errors"]) == 1
    assert result["errors"][0]["record"] == 2

    assert len(result["results"]) == 2
    assert result["results"][0]["stage"] == "validation"
    assert result["results"][1]["stage"] == "import"

    # Only the valid record should be sent to WooCommerce.
    assert len(client.calls) == 1


def test_import_fulfillments_handles_api_failure(
    fulfillment_import_records,
):
    client = MockWooCommerceClient(
        error=WooCommerceAPIError(
            "WooCommerce server error",
            500,
        )
    )
    manager = FulfillmentManager(client=client)

    result = manager.import_fulfillments(
        fulfillment_import_records,
        confirm=True,
    )

    assert result["success"] is False
    assert result["total_records"] == 1
    assert result["prepared_count"] == 1
    assert result["imported_count"] == 0
    assert result["failed_count"] == 1

    assert len(result["results"]) == 1

    failed_result = result["results"][0]

    assert failed_result["order_id"] == 25
    assert failed_result["success"] is False
    assert failed_result["stage"] == "import"
    assert failed_result["message"] == (
        "WooCommerce server error"
    )

    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "POST"
