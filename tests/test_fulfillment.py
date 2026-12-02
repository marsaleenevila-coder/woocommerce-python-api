import pytest

from api_client import WooCommerceAPIError
from app.services.fulfillment_service import (
    _check_product_stock,
    _classify_product,
    preview_order_fulfillment,
)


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


def test_classify_product_as_digital():
    product = {"downloadable": True, "virtual": False}

    assert _classify_product(product) == "digital"


def test_classify_virtual_product_as_digital():
    product = {"downloadable": False, "virtual": True}

    assert _classify_product(product) == "digital"


def test_classify_product_as_physical():
    product = {"downloadable": False, "virtual": False}

    assert _classify_product(product) == "physical"


def test_check_product_stock_available_without_stock_management():
    product = {
        "stock_status": "instock",
        "manage_stock": False,
    }

    result = _check_product_stock(product, 2)

    assert result["available"] is True


def test_check_product_stock_available_with_sufficient_stock():
    product = {
        "stock_status": "instock",
        "manage_stock": True,
        "stock_quantity": 10,
    }

    result = _check_product_stock(product, 3)

    assert result["available"] is True


def test_check_product_stock_rejects_out_of_stock():
    product = {
        "stock_status": "outofstock",
        "manage_stock": False,
    }

    result = _check_product_stock(product, 1)

    assert result["available"] is False
    assert "outofstock" in result["reason"]


def test_check_product_stock_rejects_insufficient_stock():
    product = {
        "stock_status": "instock",
        "manage_stock": True,
        "stock_quantity": 2,
    }

    result = _check_product_stock(product, 5)

    assert result["available"] is False
    assert "Insufficient stock" in result["reason"]


def test_check_product_stock_rejects_missing_managed_stock_quantity():
    product = {
        "stock_status": "instock",
        "manage_stock": True,
        "stock_quantity": None,
    }

    result = _check_product_stock(product, 1)

    assert result["available"] is False
    assert "quantity is unavailable" in result["reason"]


def test_preview_physical_cod_order_is_eligible():
    order = {
        "id": 501,
        "number": "501",
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Python Automation Scripts Bundle",
                "quantity": 2,
            }
        ],
    }

    product = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "sku": "PY-AUTO-001",
        "downloadable": False,
        "virtual": False,
        "stock_status": "instock",
        "manage_stock": True,
        "stock_quantity": 10,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 501)

    assert result["order_id"] == 501
    assert result["fulfillment_type"] == "physical"
    assert result["products_available"] is True
    assert result["payment_eligible"] is True
    assert result["eligible_for_fulfillment"] is True

    assert len(client.calls) == 2
    assert all(call["method"] == "GET" for call in client.calls)
    assert client.calls[0]["endpoint"] == "orders/501"
    assert client.calls[1]["endpoint"] == "products/387"


def test_preview_physical_order_rejects_insufficient_stock():
    order = {
        "id": 502,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Python Automation Scripts Bundle",
                "quantity": 5,
            }
        ],
    }

    product = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "downloadable": False,
        "virtual": False,
        "stock_status": "instock",
        "manage_stock": True,
        "stock_quantity": 2,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 502)

    assert result["fulfillment_type"] == "physical"
    assert result["products_available"] is False
    assert result["eligible_for_fulfillment"] is False
    assert "unavailable" in result["message"].lower()


def test_preview_physical_order_requires_payment_for_non_cod():
    order = {
        "id": 503,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Physical Product",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 387,
        "name": "Physical Product",
        "downloadable": False,
        "virtual": False,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 503)

    assert result["fulfillment_type"] == "physical"
    assert result["payment_eligible"] is False
    assert result["eligible_for_fulfillment"] is False
    assert "Payment must be confirmed" in result["payment_message"]


def test_preview_paid_digital_order_is_eligible():
    order = {
        "id": 504,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": "2026-12-02T10:00:00",
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 504)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is True
    assert result["payment_eligible"] is True
    assert result["eligible_for_fulfillment"] is True


def test_preview_unpaid_digital_order_is_not_eligible():
    order = {
        "id": 505,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 505)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is False
    assert result["payment_eligible"] is False
    assert result["eligible_for_fulfillment"] is False
    assert "requires confirmed payment" in result["payment_message"]


def test_preview_paid_digital_order_is_eligible():
    order = {
        "id": 504,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": "2026-12-02T10:00:00",
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 504)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is True
    assert result["payment_eligible"] is True
    assert result["eligible_for_fulfillment"] is True


def test_preview_unpaid_digital_order_is_not_eligible():
    order = {
        "id": 505,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 505)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is False
    assert result["payment_eligible"] is False
    assert result["eligible_for_fulfillment"] is False
    assert "requires confirmed payment" in result["payment_message"]


def test_preview_paid_digital_order_is_eligible():
    order = {
        "id": 504,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": "2026-12-02T10:00:00",
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 504)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is True
    assert result["payment_eligible"] is True
    assert result["eligible_for_fulfillment"] is True


def test_preview_unpaid_digital_order_is_not_eligible():
    order = {
        "id": 505,
        "status": "processing",
        "payment_method": "bacs",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 384,
                "name": "FastAPI Authentication Starter Kit",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 384,
        "name": "FastAPI Authentication Starter Kit",
        "downloadable": True,
        "virtual": True,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 505)

    assert result["fulfillment_type"] == "digital"
    assert result["is_paid"] is False
    assert result["payment_eligible"] is False
    assert result["eligible_for_fulfillment"] is False
    assert "requires confirmed payment" in result["payment_message"]


def test_preview_order_with_no_line_items():
    order = {
        "id": 508,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [],
    }

    client = MockWooCommerceClient(responses=[order])

    result = preview_order_fulfillment(client, 508)

    assert result["fulfillment_type"] == "unknown"
    assert result["eligible_for_fulfillment"] is False
    assert result["items"] == []
    assert "no valid line items" in result["message"].lower()
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "line_item",
    [
        {"product_id": 0, "quantity": 1},
        {"product_id": -1, "quantity": 1},
        {"product_id": 387, "quantity": 0},
        {"product_id": 387, "quantity": -1},
        {"product_id": 387, "quantity": True},
        {"product_id": 387, "quantity": 1.5},
        {"product_id": None, "quantity": 1},
    ],
)
def test_preview_order_rejects_invalid_line_item(line_item):
    order = {
        "id": 509,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [line_item],
    }

    client = MockWooCommerceClient(responses=[order])

    result = preview_order_fulfillment(client, 509)

    assert result["eligible_for_fulfillment"] is False
    assert result["products_available"] is False
    assert result["items"][0]["available"] is False
    assert "Invalid product ID or quantity" in result["items"][0]["reason"]
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "status",
    ["completed", "cancelled", "refunded", "failed"],
)
def test_preview_order_rejects_ineligible_order_status(status):
    order = {
        "id": 510,
        "status": status,
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Physical Product",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 387,
        "name": "Physical Product",
        "downloadable": False,
        "virtual": False,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 510)

    assert result["eligible_for_fulfillment"] is False
    assert f"Order status '{status}' is not eligible." == result["message"]


def test_preview_order_with_no_line_items():
    order = {
        "id": 508,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [],
    }

    client = MockWooCommerceClient(responses=[order])

    result = preview_order_fulfillment(client, 508)

    assert result["fulfillment_type"] == "unknown"
    assert result["eligible_for_fulfillment"] is False
    assert result["items"] == []
    assert "no valid line items" in result["message"].lower()
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "line_item",
    [
        {"product_id": 0, "quantity": 1},
        {"product_id": -1, "quantity": 1},
        {"product_id": 387, "quantity": 0},
        {"product_id": 387, "quantity": -1},
        {"product_id": 387, "quantity": True},
        {"product_id": 387, "quantity": 1.5},
        {"product_id": None, "quantity": 1},
    ],
)
def test_preview_order_rejects_invalid_line_item(line_item):
    order = {
        "id": 509,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [line_item],
    }

    client = MockWooCommerceClient(responses=[order])

    result = preview_order_fulfillment(client, 509)

    assert result["eligible_for_fulfillment"] is False
    assert result["products_available"] is False
    assert result["items"][0]["available"] is False
    assert "Invalid product ID or quantity" in result["items"][0]["reason"]
    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "status",
    ["completed", "cancelled", "refunded", "failed"],
)
def test_preview_order_rejects_ineligible_order_status(status):
    order = {
        "id": 510,
        "status": status,
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Physical Product",
                "quantity": 1,
            }
        ],
    }

    product = {
        "id": 387,
        "name": "Physical Product",
        "downloadable": False,
        "virtual": False,
        "stock_status": "instock",
        "manage_stock": False,
    }

    client = MockWooCommerceClient(responses=[order, product])

    result = preview_order_fulfillment(client, 510)

    assert result["eligible_for_fulfillment"] is False
    assert f"Order status '{status}' is not eligible." == result["message"]


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        "invalid response",
        {},
        {"status": "processing"},
    ],
)
def test_preview_rejects_invalid_order_response(response):
    client = MockWooCommerceClient(responses=[response])

    with pytest.raises(
        WooCommerceAPIError,
        match="Invalid order response",
    ):
        preview_order_fulfillment(client, 511)

    assert len(client.calls) == 1


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        "invalid response",
        {},
        {"name": "Product without ID"},
    ],
)
def test_preview_rejects_invalid_product_response(response):
    order = {
        "id": 512,
        "status": "processing",
        "payment_method": "cod",
        "date_paid": None,
        "line_items": [
            {
                "product_id": 387,
                "name": "Physical Product",
                "quantity": 1,
            }
        ],
    }

    client = MockWooCommerceClient(responses=[order, response])

    with pytest.raises(
        WooCommerceAPIError,
        match="Invalid product response",
    ):
        preview_order_fulfillment(client, 512)

    assert len(client.calls) == 2

@pytest.mark.parametrize(
    "order_id",
    [0, -1, True, False, 1.5, "501"],
)
def test_preview_rejects_invalid_order_id(order_id):
    client = MockWooCommerceClient()

    with pytest.raises(ValueError):
        preview_order_fulfillment(client, order_id)

    assert len(client.calls) == 0