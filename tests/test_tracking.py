import pytest

from app.services.tracking_service import retrieve_order_tracking


class MockWooCommerceClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, endpoint, params=None, data=None):
        self.calls.append({
            "method": method,
            "endpoint": endpoint,
            "params": params,
            "data": data,
        })

        if not self.responses:
            raise AssertionError("No mock response available.")

        return self.responses.pop(0)


def test_retrieve_tracking_information():
    client = MockWooCommerceClient([
        [
            {
                "id": 1,
                "status": "fulfilled",
                "is_fulfilled": "1",
                "date_updated": "2026-12-03T06:14:18Z",
            }
        ],
        [
            {"key": "_shipment_provider", "value": "india_post"},
            {"key": "_tracking_number", "value": "REAL-TRACKING-001"},
            {"key": "_tracking_url", "value": "https://example.org/track/001"},
            {"key": "_date_fulfilled", "value": "2026-12-03T06:14:18Z"},
        ],
    ])

    result = retrieve_order_tracking(client, 501)

    shipment = result["fulfillments"][0]

    assert result["order_id"] == 501
    assert shipment["fulfillment_id"] == 1
    assert shipment["status"] == "fulfilled"
    assert shipment["is_fulfilled"] is True
    assert shipment["shipment_provider"] == "india_post"
    assert shipment["tracking_number"] == "REAL-TRACKING-001"
    assert shipment["tracking_url"] == "https://example.org/track/001"

    assert len(client.calls) == 2
    assert all(call["method"] == "GET" for call in client.calls)


def test_custom_carrier_name():
    client = MockWooCommerceClient([
        [{"id": 2, "status": "fulfilled", "is_fulfilled": "1"}],
        [
            {"key": "_shipment_provider", "value": "other"},
            {"key": "_provider_name", "value": "Custom Courier"},
        ],
    ])

    result = retrieve_order_tracking(client, 501)

    assert result["fulfillments"][0]["shipment_provider"] == "Custom Courier"


def test_missing_tracking_information_returns_none():
    client = MockWooCommerceClient([
        [{"id": 3, "status": "fulfilled", "is_fulfilled": "1"}],
        [],
    ])

    result = retrieve_order_tracking(client, 501)

    shipment = result["fulfillments"][0]

    assert shipment["shipment_provider"] is None
    assert shipment["tracking_number"] is None
    assert shipment["tracking_url"] is None


def test_multiple_shipments_are_returned():
    client = MockWooCommerceClient([
        [
            {"id": 4, "status": "fulfilled", "is_fulfilled": "1"},
            {"id": 5, "status": "fulfilled", "is_fulfilled": "1"},
        ],
        [{"key": "_tracking_number", "value": "TRACK-004"}],
        [{"key": "_tracking_number", "value": "TRACK-005"}],
    ])

    result = retrieve_order_tracking(client, 501)

    assert len(result["fulfillments"]) == 2
    assert result["fulfillments"][0]["tracking_number"] == "TRACK-004"
    assert result["fulfillments"][1]["tracking_number"] == "TRACK-005"


@pytest.mark.parametrize("order_id", [0, -1, True, False, 1.5, "501", None])
def test_invalid_order_id_makes_no_api_request(order_id):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError, match="positive integer"):
        retrieve_order_tracking(client, order_id)

    assert client.calls == []


def test_invalid_fulfillment_response():
    client = MockWooCommerceClient([{"id": 1}])

    with pytest.raises(ValueError, match="Invalid fulfillment response"):
        retrieve_order_tracking(client, 501)


@pytest.mark.parametrize(
    "tracking_url",
    [
        "javascript:alert(1)",
        "ftp://example.org/track",
        "https:///missing-host",
        "https://user:password@example.org/track",
        123,
    ],
)
def test_rejects_invalid_tracking_url(tracking_url):
    client = MockWooCommerceClient([
        [{"id": 6, "status": "fulfilled"}],
        [{"key": "_tracking_url", "value": tracking_url}],
    ])

    with pytest.raises(ValueError, match="Tracking URL"):
        retrieve_order_tracking(client, 501)


def test_rejects_duplicate_metadata_keys():
    client = MockWooCommerceClient([
        [{"id": 7, "status": "fulfilled"}],
        [
            {"key": "_tracking_number", "value": "TRACK-001"},
            {"key": "_tracking_number", "value": "TRACK-002"},
        ],
    ])

    with pytest.raises(ValueError, match="Duplicate metadata key"):
        retrieve_order_tracking(client, 501)


def test_empty_fulfillment_list():
    client = MockWooCommerceClient([[]])

    result = retrieve_order_tracking(client, 501)

    assert result == {
        "order_id": 501,
        "fulfillments": [],
    }
