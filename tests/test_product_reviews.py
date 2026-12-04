import pytest

from api_client import WooCommerceAPIError

from app.schemas.product_review_schema import (
    ProductReviewBatchRequest,
    ProductReviewCreate,
    ProductReviewUpdate,
)
from app.services.product_review_service import (
    list_product_reviews,
    retrieve_product_review,
    create_product_review,
    update_product_review,
    delete_product_review,
    batch_product_reviews,
)


class FakeWooCommerceClient:
    """Mock WooCommerce client for product review service tests."""

    def __init__(self, response=None):
        self.response = response if response is not None else {}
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

        if isinstance(self.response, Exception):
            raise self.response

        return self.response


def test_list_product_reviews():
    client = FakeWooCommerceClient({
        "data": [],
        "total": 0,
        "total_pages": 0,
    })

    result = list_product_reviews(client)

    assert result == {
        "page": 1,
        "per_page": 10,
        "total": 0,
        "total_pages": 0,
        "items": [],
    }

    assert client.calls[0]["method"] == "GET"
    assert client.calls[0]["endpoint"] == "products/reviews"
    assert client.calls[0]["params"] == {
        "page": 1,
        "per_page": 10,
    }
    assert client.calls[0]["return_metadata"] is True


def test_list_product_reviews_with_filters():
    client = FakeWooCommerceClient({
        "data": [],
        "total": 0,
        "total_pages": 0,
    })

    result = list_product_reviews(
        client,
        page=2,
        per_page=5,
        product=47,
        status="approved",
    )

    assert result["page"] == 2
    assert result["per_page"] == 5
    assert client.calls[0]["params"] == {
        "product": 47,
        "status": "approved",
        "page": 2,
        "per_page": 5,
    }

def test_retrieve_product_review():
    client = FakeWooCommerceClient({"id": 10})

    result = retrieve_product_review(client, 10)

    assert result["id"] == 10
    assert client.calls[0]["endpoint"] == "products/reviews/10"


@pytest.mark.parametrize("review_id", [0, -1, True, "10", None])
def test_retrieve_product_review_invalid_id(review_id):
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        retrieve_product_review(client, review_id)

    assert client.calls == []


def test_create_product_review():
    client = FakeWooCommerceClient({"id": 20})

    review = ProductReviewCreate(
        product_id=47,
        review="Excellent product",
        reviewer="Test User",
        rating=5,
    )

    result = create_product_review(client, review)

    assert result["id"] == 20
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["endpoint"] == "products/reviews"
    assert client.calls[0]["data"]["product_id"] == 47


def test_create_product_review_with_dictionary():
    client = FakeWooCommerceClient({"id": 21})

    create_product_review(
        client,
        {
            "product_id": 47,
            "review": "Very useful",
            "rating": 4,
        },
    )

    assert client.calls[0]["data"]["rating"] == 4


@pytest.mark.parametrize(
    "review_data",
    [
        {},
        {"product_id": 0, "review": "Good"},
        {"product_id": 47, "review": ""},
        {"product_id": 47, "review": "Good", "rating": 6},
        {"product_id": 47, "review": "Good", "rating": -1},
        {"product_id": True, "review": "Good"},
    ],
)
def test_create_product_review_invalid_data(review_data):
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        create_product_review(client, review_data)

    assert client.calls == []


def test_update_product_review():
    client = FakeWooCommerceClient({"id": 10, "rating": 4})

    result = update_product_review(
        client,
        10,
        ProductReviewUpdate(rating=4),
    )

    assert result["rating"] == 4
    assert client.calls[0]["method"] == "PUT"
    assert client.calls[0]["endpoint"] == "products/reviews/10"


def test_update_product_review_with_dictionary():
    client = FakeWooCommerceClient({"id": 10})

    update_product_review(
        client,
        10,
        {"review": "Updated review"},
    )

    assert client.calls[0]["data"] == {
        "review": "Updated review"
    }


def test_update_product_review_rejects_empty_data():
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        update_product_review(client, 10, {})

    assert client.calls == []


def test_update_product_review_rejects_invalid_rating():
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        update_product_review(
            client,
            10,
            {"rating": 8},
        )

    assert client.calls == []


def test_delete_product_review():
    client = FakeWooCommerceClient({"deleted": True})

    result = delete_product_review(client, 10)

    assert result["deleted"] is True
    assert client.calls[0]["method"] == "DELETE"
    assert client.calls[0]["endpoint"] == "products/reviews/10"
    assert client.calls[0]["params"] == {"force": True}


@pytest.mark.parametrize("review_id", [0, -1, True, "10"])
def test_delete_product_review_invalid_id(review_id):
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        delete_product_review(client, review_id)

    assert client.calls == []


def test_batch_product_reviews():
    client = FakeWooCommerceClient({"create": [{"id": 30}]})

    batch = ProductReviewBatchRequest(
        create=[
            ProductReviewCreate(
                product_id=47,
                review="Great product",
            )
        ]
    )

    result = batch_product_reviews(client, batch)

    assert result["create"][0]["id"] == 30
    assert client.calls[0]["method"] == "POST"
    assert client.calls[0]["endpoint"] == "products/reviews/batch"


def test_batch_product_reviews_with_dictionary():
    client = FakeWooCommerceClient({"update": [{"id": 10}]})

    batch_product_reviews(
        client,
        {
            "update": [
                {
                    "id": 10,
                    "rating": 5,
                }
            ]
        },
    )

    assert client.calls[0]["data"]["update"][0]["id"] == 10


@pytest.mark.parametrize(
    "batch_data",
    [
        {},
        {"unsupported": []},
        {"create": "invalid"},
        {"create": [{"product_id": 0, "review": "Bad"}]},
        {"update": [{"id": 0, "rating": 5}]},
        {"update": [{"id": 10}]},
        {"delete": [0]},
        {"delete": [True]},
        {"create": [{"product_id": 47, "review": "Good"}] * 101},
    ],
)
def test_batch_product_reviews_invalid_data(batch_data):
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        batch_product_reviews(client, batch_data)

    assert client.calls == []


def test_batch_product_reviews_rejects_empty_operations():
    client = FakeWooCommerceClient()

    with pytest.raises(ValueError):
        batch_product_reviews(
            client,
            {
                "create": [],
                "update": [],
                "delete": [],
            },
        )

    assert client.calls == []


def test_product_review_api_error():
    client = FakeWooCommerceClient(
        WooCommerceAPIError("WooCommerce API error")
    )

    with pytest.raises(WooCommerceAPIError):
        retrieve_product_review(client, 10)