import pytest

from api_client import WooCommerceAPIError
from orders import (
    create_order,
    get_order_by_id,
    get_orders,
    get_orders_by_status,
)


class MockWooCommerceClient:
    def __init__(self, responses=None, error=None):
        self.responses = list(responses or [])
        self.error = error
        self.calls = []

    def request(self, method, endpoint, params=None, data=None, return_metadata=False):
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


def test_create_order_success():
    client = MockWooCommerceClient(
        responses=[{"id": 501, "status": "processing"}]
    )

    result = create_order(
        client=client,
        product_id=387,
        quantity=2,
        status="processing",
    )

    assert result["id"] == 501
    assert result["status"] == "processing"

    assert len(client.calls) == 1

    call = client.calls[0]
    assert call["method"] == "POST"
    assert call["endpoint"] == "orders"
    assert call["data"]["status"] == "processing"
    assert call["data"]["line_items"][0]["product_id"] == 387
    assert call["data"]["line_items"][0]["quantity"] == 2


@pytest.mark.parametrize(
    "status",
    ["invalid", "", "shipped", "PROCESSING"],
)
def test_create_order_rejects_invalid_status(status):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        create_order(
            client=client,
            product_id=387,
            quantity=1,
            status=status,
        )

    assert len(client.calls) == 0


@pytest.mark.parametrize(
    "product_id, quantity",
    [
        (0, 1),
        (-1, 1),
        (387, 0),
        (387, -1),
    ],
)
def test_create_order_rejects_invalid_product_or_quantity(
    product_id,
    quantity,
):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        create_order(
            client=client,
            product_id=product_id,
            quantity=quantity,
            status="processing",
        )

    assert len(client.calls) == 0


def test_get_order_by_id_success():
    client = MockWooCommerceClient(
        responses=[{"id": 501, "status": "completed"}]
    )

    result = get_order_by_id(client, 501)

    assert result["id"] == 501
    assert result["status"] == "completed"

    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "orders/501"


@pytest.mark.parametrize("order_id", [0, -1])
def test_get_order_by_id_rejects_invalid_id(order_id):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        get_order_by_id(client, order_id)

    assert len(client.calls) == 0


def test_get_orders_success():
    mock_orders = [
        {"id": 501, "status": "processing"},
        {"id": 502, "status": "completed"},
    ]

    client = MockWooCommerceClient(responses=[mock_orders])

    result = get_orders(client)

    assert result == mock_orders
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "orders"


def test_get_orders_by_status_success():
    mock_orders = [
        {"id": 501, "status": "processing"},
    ]

    client = MockWooCommerceClient(responses=[mock_orders])

    result = get_orders_by_status(client, "processing")

    assert result == mock_orders
    assert len(client.calls) == 1
    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "orders"
    assert client.calls[0]["params"]["status"] == "processing"


@pytest.mark.parametrize(
    "status",
    ["invalid", "", "PROCESSING", "shipped"],
)
def test_get_orders_by_status_rejects_invalid_status(status):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        get_orders_by_status(client, status)

    assert len(client.calls) == 0


@pytest.mark.parametrize(
    "product_id, quantity",
    [
        (True, 1),
        (False, 1),
        (387, True),
        (387, False),
        (387.5, 1),
        (387, 1.5),
        ("387", 1),
        (387, "2"),
    ],
)
def test_create_order_rejects_non_integer_inputs(
    product_id,
    quantity,
):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        create_order(
            client=client,
            product_id=product_id,
            quantity=quantity,
            status="processing",
        )

    assert len(client.calls) == 0


@pytest.mark.parametrize(
    "order_id",
    [True, False, 1.5, "501"],
)
def test_get_order_by_id_rejects_non_integer_id(order_id):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        get_order_by_id(client, order_id)

    assert len(client.calls) == 0


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        "invalid response",
        {"status": "processing"},
    ],
)
def test_create_order_rejects_invalid_api_response(response):
    client = MockWooCommerceClient(responses=[response])

    with pytest.raises(WooCommerceAPIError):
        create_order(
            client=client,
            product_id=387,
            quantity=1,
            status="processing",
        )

    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        "invalid response",
        {"status": "completed"},
    ],
)
def test_get_order_by_id_rejects_invalid_api_response(response):
    client = MockWooCommerceClient(responses=[response])

    with pytest.raises(WooCommerceAPIError):
        get_order_by_id(client, 501)

    assert len(client.calls) == 1


def test_get_order_by_id_propagates_api_error():
    client = MockWooCommerceClient(
        error=WooCommerceAPIError("Order not found.")
    )

    with pytest.raises(WooCommerceAPIError, match="Order not found"):
        get_order_by_id(client, 501)

    assert len(client.calls) == 1


def test_create_order_propagates_api_error():
    client = MockWooCommerceClient(
        error=WooCommerceAPIError("Order creation failed.")
    )

    with pytest.raises(WooCommerceAPIError, match="Order creation failed"):
        create_order(
            client=client,
            product_id=387,
            quantity=1,
            status="processing",
        )

    assert len(client.calls) == 1

