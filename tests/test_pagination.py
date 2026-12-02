import pytest
from fastapi import HTTPException

from api_client import WooCommerceAPIError
from pagination import fetch_all_pages
from app.services.pagination_service import get_paginated_records


class MockWooCommerceClient:
    """Mock WooCommerce client without live API requests."""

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
            "return_metadata": return_metadata,
        })

        if self.error:
            raise self.error

        if not self.responses:
            raise AssertionError("No mock response available.")

        return self.responses.pop(0)


# --------------------------------------------------
# fetch_all_pages() TESTS
# --------------------------------------------------

def test_fetch_all_pages_retrieves_multiple_pages():
    client = MockWooCommerceClient([
        [{"id": 1}, {"id": 2}],
        [{"id": 3}, {"id": 4}],
        [{"id": 5}],
    ])

    result = fetch_all_pages(
        client,
        "orders",
        per_page=2,
    )

    assert [item["id"] for item in result] == [1, 2, 3, 4, 5]
    assert len(client.calls) == 3
    assert client.calls[0]["params"]["page"] == 1
    assert client.calls[1]["params"]["page"] == 2
    assert client.calls[2]["params"]["page"] == 3


def test_fetch_all_pages_stops_on_empty_page():
    client = MockWooCommerceClient([
        [{"id": 1}, {"id": 2}],
        [],
    ])

    result = fetch_all_pages(client, "orders", per_page=2)

    assert result == [{"id": 1}, {"id": 2}]
    assert len(client.calls) == 2


def test_fetch_all_pages_stops_when_page_is_not_full():
    client = MockWooCommerceClient([
        [{"id": 1}, {"id": 2}],
        [{"id": 3}],
    ])

    result = fetch_all_pages(client, "orders", per_page=2)

    assert len(result) == 3
    assert len(client.calls) == 2


def test_fetch_all_pages_returns_empty_list():
    client = MockWooCommerceClient([[]])

    result = fetch_all_pages(client, "orders")

    assert result == []
    assert len(client.calls) == 1


def test_fetch_all_pages_rejects_invalid_response():
    client = MockWooCommerceClient([
        {"message": "Invalid response"}
    ])

    with pytest.raises(
        WooCommerceAPIError,
        match="Invalid response",
    ):
        fetch_all_pages(client, "orders")


@pytest.mark.parametrize(
    "per_page",
    [0, -1, 101, 1.5, "10", True, False],
)
def test_fetch_all_pages_rejects_invalid_per_page(per_page):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError, match="per_page"):
        fetch_all_pages(
            client,
            "orders",
            per_page=per_page,
        )

    assert client.calls == []


def test_fetch_all_pages_preserves_original_params():
    original_params = {
        "status": "processing",
        "orderby": "date",
    }

    client = MockWooCommerceClient([
        [{"id": 1}],
    ])

    fetch_all_pages(
        client,
        "orders",
        params=original_params,
        per_page=10,
    )

    assert original_params == {
        "status": "processing",
        "orderby": "date",
    }

    assert client.calls[0]["params"]["status"] == "processing"
    assert client.calls[0]["params"]["page"] == 1


# --------------------------------------------------
# get_paginated_records() TESTS
# --------------------------------------------------

def test_get_paginated_records_returns_metadata():
    client = MockWooCommerceClient([
        {
            "data": [{"id": 1}, {"id": 2}],
            "total": 25,
            "total_pages": 13,
        }
    ])

    result = get_paginated_records(
        client,
        "orders",
        page=2,
        per_page=2,
    )

    assert result == {
        "page": 2,
        "per_page": 2,
        "total": 25,
        "total_pages": 13,
        "items": [{"id": 1}, {"id": 2}],
    }

    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "orders"
    assert client.calls[0]["params"]["page"] == 2
    assert client.calls[0]["params"]["per_page"] == 2
    assert client.calls[0]["return_metadata"] is True


def test_get_paginated_records_preserves_original_params():
    original_params = {
        "status": "completed",
        "orderby": "date",
    }

    client = MockWooCommerceClient([
        {
            "data": [{"id": 5}],
            "total": 1,
            "total_pages": 1,
        }
    ])

    get_paginated_records(
        client,
        "orders",
        params=original_params,
    )

    assert original_params == {
        "status": "completed",
        "orderby": "date",
    }


@pytest.mark.parametrize("page", [0, -1])
def test_get_paginated_records_rejects_invalid_page(page):
    client = MockWooCommerceClient([])

    with pytest.raises(HTTPException) as exc_info:
        get_paginated_records(
            client,
            "orders",
            page=page,
        )

    assert exc_info.value.status_code == 422
    assert client.calls == []


@pytest.mark.parametrize(
    "per_page",
    [0, -1, 101],
)
def test_get_paginated_records_rejects_invalid_per_page(per_page):
    client = MockWooCommerceClient([])

    with pytest.raises(HTTPException) as exc_info:
        get_paginated_records(
            client,
            "orders",
            per_page=per_page,
        )

    assert exc_info.value.status_code == 422
    assert client.calls == []


def test_get_paginated_records_rejects_invalid_data():
    client = MockWooCommerceClient([
        {
            "data": "invalid",
            "total": 1,
            "total_pages": 1,
        }
    ])

    with pytest.raises(
        HTTPException,
        match="Expected a list of records",
    ) as exc_info:
        get_paginated_records(client, "orders")

    assert exc_info.value.status_code == 502


def test_get_paginated_records_converts_api_error():
    client = MockWooCommerceClient(
        error=WooCommerceAPIError(
            "WooCommerce unavailable",
            status_code=503,
        )
    )

    with pytest.raises(HTTPException) as exc_info:
        get_paginated_records(client, "orders")

    assert exc_info.value.status_code == 502
    assert "WooCommerce unavailable" in exc_info.value.detail
