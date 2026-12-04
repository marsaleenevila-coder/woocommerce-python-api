import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api_client import WooCommerceAPIError

from app.core.dependencies import get_woocommerce_client
from app.routers.product_review_router import router


# --------------------------------------------------
# MOCK WOOCOMMERCE CLIENT
# --------------------------------------------------

class MockWooCommerceClient:

    def __init__(self, responses=None):
        self.responses = responses or {}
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

        key = (method, endpoint)

        if key not in self.responses:
            raise AssertionError(
                f"Unexpected API request: {method} {endpoint}"
            )

        response = self.responses[key]

        if isinstance(response, Exception):
            raise response

        return response


# --------------------------------------------------
# TEST APP AND CLIENT
# --------------------------------------------------

@pytest.fixture
def setup_client():

    mock_client = MockWooCommerceClient()

    app = FastAPI()
    app.include_router(router)

    app.dependency_overrides[get_woocommerce_client] = (
        lambda: mock_client
    )

    client = TestClient(app)

    yield client, mock_client

    app.dependency_overrides.clear()


def make_review(review_id=10, product_id=47):
    return {
        "id": review_id,
        "product_id": product_id,
        "status": "approved",
        "reviewer": "Test User",
        "reviewer_email": "test@example.com",
        "review": "Excellent product",
        "rating": 5,
        "verified": True,
        "date_created": "2026-12-04T10:00:00",
        "date_created_gmt": "2026-12-04T04:30:00",
    }


def make_list_response(reviews=None):
    reviews = reviews or []

    return {
        "page": 1,
        "per_page": 10,
        "total": len(reviews),
        "total_pages": 1 if reviews else 0,
        "items": reviews,
    }


# --------------------------------------------------
# 1. LIST PRODUCT REVIEWS
# --------------------------------------------------

def test_list_product_reviews(setup_client):

    client, mock = setup_client

    reviews = [
        make_review(10),
        make_review(11),
    ]

    mock.responses[("GET", "products/reviews")] = {
        "data": reviews,
        "total": 2,
        "total_pages": 1,
    }

    response = client.get("/api/v1/products/reviews")

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 2

    assert mock.calls[0]["method"] == "GET"


def test_list_product_reviews_with_filters(setup_client):

    client, mock = setup_client

    mock.responses[("GET", "products/reviews")] = {
        "data": [],
        "total": 0,
        "total_pages": 0,
    }

    response = client.get(
        "/api/v1/products/reviews",
        params={
            "page": 2,
            "per_page": 5,
            "product": 47,
            "status": "approved",
        },
    )

    assert response.status_code == 200

    assert mock.calls[0]["params"] == {
        "product": 47,
        "status": "approved",
        "page": 2,
        "per_page": 5,
    }


def test_list_product_reviews_invalid_pagination(setup_client):

    client, mock = setup_client

    response = client.get(
        "/api/v1/products/reviews",
        params={"page": 0},
    )

    assert response.status_code == 422
    assert mock.calls == []


# --------------------------------------------------
# 2. RETRIEVE PRODUCT REVIEW
# --------------------------------------------------

def test_retrieve_product_review(setup_client):

    client, mock = setup_client

    mock.responses[("GET", "products/reviews/10")] = (
        make_review(10)
    )

    response = client.get("/api/v1/products/reviews/10")

    assert response.status_code == 200
    assert response.json()["id"] == 10
    assert response.json()["product_id"] == 47


def test_retrieve_product_review_invalid_id(setup_client):

    client, mock = setup_client

    response = client.get("/api/v1/products/reviews/0")

    assert response.status_code == 422
    assert mock.calls == []


# --------------------------------------------------
# 3. CREATE PRODUCT REVIEW
# --------------------------------------------------

def test_create_product_review(setup_client):

    client, mock = setup_client

    mock.responses[("POST", "products/reviews")] = (
        make_review(20)
    )

    response = client.post(
        "/api/v1/products/reviews",
        json={
            "product_id": 47,
            "review": "Excellent product",
            "reviewer": "Test User",
            "reviewer_email": "test@example.com",
            "rating": 5,
        },
    )

    assert response.status_code == 201
    assert response.json()["id"] == 20

    assert mock.calls[0]["data"]["product_id"] == 47
    assert mock.calls[0]["data"]["rating"] == 5


def test_create_product_review_missing_product_id(setup_client):

    client, mock = setup_client

    response = client.post(
        "/api/v1/products/reviews",
        json={"review": "Excellent product"},
    )

    assert response.status_code == 422
    assert mock.calls == []


def test_create_product_review_invalid_rating(setup_client):

    client, mock = setup_client

    response = client.post(
        "/api/v1/products/reviews",
        json={
            "product_id": 47,
            "review": "Excellent product",
            "rating": 8,
        },
    )

    assert response.status_code == 422
    assert mock.calls == []


# --------------------------------------------------
# 4. UPDATE PRODUCT REVIEW
# --------------------------------------------------

def test_update_product_review(setup_client):

    client, mock = setup_client

    updated_review = make_review(10)
    updated_review["rating"] = 4

    mock.responses[("PUT", "products/reviews/10")] = (
        updated_review
    )

    response = client.put(
        "/api/v1/products/reviews/10",
        json={"rating": 4},
    )

    assert response.status_code == 200
    assert response.json()["rating"] == 4

    assert mock.calls[0]["method"] == "PUT"
    assert mock.calls[0]["data"] == {"rating": 4}


def test_update_product_review_invalid_id(setup_client):

    client, mock = setup_client

    response = client.put(
        "/api/v1/products/reviews/0",
        json={"rating": 4},
    )

    assert response.status_code == 422
    assert mock.calls == []


def test_update_product_review_invalid_rating(setup_client):

    client, mock = setup_client

    response = client.put(
        "/api/v1/products/reviews/10",
        json={"rating": 8},
    )

    assert response.status_code == 422
    assert mock.calls == []


# --------------------------------------------------
# 5. DELETE PRODUCT REVIEW
# --------------------------------------------------

def test_delete_product_review(setup_client):

    client, mock = setup_client

    mock.responses[("DELETE", "products/reviews/10")] = {
        "deleted": True,
        "previous": make_review(10),
    }

    response = client.delete(
        "/api/v1/products/reviews/10"
    )

    assert response.status_code == 200
    assert response.json()["deleted"] is True

    assert mock.calls[0]["method"] == "DELETE"
    assert mock.calls[0]["params"] == {"force": True}


def test_delete_product_review_invalid_id(setup_client):

    client, mock = setup_client

    response = client.delete(
        "/api/v1/products/reviews/0"
    )

    assert response.status_code == 422
    assert mock.calls == []


# --------------------------------------------------
# 6. BATCH PRODUCT REVIEWS
# --------------------------------------------------

def test_batch_create_product_reviews(setup_client):

    client, mock = setup_client

    mock.responses[("POST", "products/reviews/batch")] = {
        "create": [make_review(30)],
        "update": [],
        "delete": [],
    }

    response = client.post(
        "/api/v1/products/reviews/batch",
        json={
            "create": [
                {
                    "product_id": 47,
                    "review": "Great product",
                    "rating": 5,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["create"][0]["id"] == 30

    assert mock.calls[0]["endpoint"] == "products/reviews/batch"


def test_batch_update_product_reviews(setup_client):

    client, mock = setup_client

    updated_review = make_review(10)
    updated_review["rating"] = 4

    mock.responses[("POST", "products/reviews/batch")] = {
        "create": [],
        "update": [updated_review],
        "delete": [],
    }

    response = client.post(
        "/api/v1/products/reviews/batch",
        json={
            "update": [
                {
                    "id": 10,
                    "rating": 4,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["update"][0]["rating"] == 4


def test_batch_delete_product_reviews(setup_client):

    client, mock = setup_client

    mock.responses[("POST", "products/reviews/batch")] = {
        "create": [],
        "update": [],
        "delete": [
            {
                "deleted": True,
                "previous": make_review(10),
            }
        ],
    }

    response = client.post(
        "/api/v1/products/reviews/batch",
        json={"delete": [10]},
    )

    assert response.status_code == 200
    assert response.json()["delete"][0]["deleted"] is True


def test_batch_product_reviews_invalid_id(setup_client):

    client, mock = setup_client

    response = client.post(
        "/api/v1/products/reviews/batch",
        json={
            "delete": [0],
        },
    )

    assert response.status_code == 400
    assert "positive integer" in response.json()["detail"]
    assert mock.calls == []


# --------------------------------------------------
# 7. ERROR HANDLING
# --------------------------------------------------

def test_product_review_api_error(setup_client):

    client, mock = setup_client

    mock.responses[("GET", "products/reviews/10")] = (
        WooCommerceAPIError("Review not found")
    )

    response = client.get("/api/v1/products/reviews/10")

    assert response.status_code == 502
    assert "Review not found" in response.json()["detail"]