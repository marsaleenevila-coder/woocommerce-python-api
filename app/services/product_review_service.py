from typing import Any

from api_client import WooCommerceClient, WooCommerceAPIError

from app.schemas.product_review_schema import (
    ProductReviewCreate,
    ProductReviewUpdate,
    ProductReviewBatchRequest,
)

from app.services.pagination_service import get_paginated_records


ENDPOINT = "products/reviews"


def _validate_review_id(review_id: int) -> None:
    if not isinstance(review_id, int) or isinstance(review_id, bool) or review_id <= 0:
        raise ValueError("Review ID must be a positive integer.")


def _validate_product_id(product_id: int) -> None:
    if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
        raise ValueError("Product ID must be a positive integer.")


def _validate_review_data(data: dict[str, Any], *, creating: bool = False) -> None:
    if not isinstance(data, dict):
        raise ValueError("Review data must be a dictionary.")

    if creating:
        _validate_product_id(data.get("product_id"))
        if not isinstance(data.get("review"), str) or not data["review"].strip():
            raise ValueError("Review text is required.")
    elif not data:
        raise ValueError("At least one field must be provided for an update.")

    if "product_id" in data and data["product_id"] is not None:
        _validate_product_id(data["product_id"])

    if "rating" in data and data["rating"] is not None:
        rating = data["rating"]
        if not isinstance(rating, int) or isinstance(rating, bool) or not 0 <= rating <= 5:
            raise ValueError("Rating must be an integer between 0 and 5.")

    if "review" in data and data["review"] is not None:
        if not isinstance(data["review"], str) or not data["review"].strip():
            raise ValueError("Review text cannot be empty.")


def list_product_reviews(
    client: WooCommerceClient,
    page: int = 1,
    per_page: int = 10,
    **filters: Any,
) -> dict[str, Any]:
    """Retrieve product reviews with pagination and optional filters."""

    return get_paginated_records(
        client=client,
        endpoint=ENDPOINT,
        page=page,
        per_page=per_page,
        params=filters or None,
    )


def retrieve_product_review(
    client: WooCommerceClient,
    review_id: int,
) -> dict[str, Any]:
    """Retrieve one product review by ID."""

    _validate_review_id(review_id)

    return client.request(
        "GET",
        f"{ENDPOINT}/{review_id}",
    )


def create_product_review(
    client: WooCommerceClient,
    review_data: ProductReviewCreate | dict[str, Any],
) -> dict[str, Any]:
    """Create a product review."""

    if isinstance(review_data, ProductReviewCreate):
        data = review_data.model_dump(exclude_unset=True)
    elif isinstance(review_data, dict):
        data = review_data
    else:
        raise ValueError("Review data must be a dictionary or ProductReviewCreate.")

    _validate_review_data(data, creating=True)

    return client.request(
        "POST",
        ENDPOINT,
        data=data,
    )


def update_product_review(
    client: WooCommerceClient,
    review_id: int,
    review_data: ProductReviewUpdate | dict[str, Any],
) -> dict[str, Any]:
    """Update an existing product review."""

    _validate_review_id(review_id)

    if isinstance(review_data, ProductReviewUpdate):
        data = review_data.model_dump(exclude_unset=True)
    elif isinstance(review_data, dict):
        data = review_data
    else:
        raise ValueError("Review data must be a dictionary or ProductReviewUpdate.")

    _validate_review_data(data)

    return client.request(
        "PUT",
        f"{ENDPOINT}/{review_id}",
        data=data,
    )


def delete_product_review(
    client: WooCommerceClient,
    review_id: int,
) -> dict[str, Any]:
    """Permanently delete a product review."""

    _validate_review_id(review_id)

    return client.request(
        "DELETE",
        f"{ENDPOINT}/{review_id}",
        params={"force": True},
    )


def batch_product_reviews(
    client: WooCommerceClient,
    batch_data: ProductReviewBatchRequest | dict[str, Any],
) -> dict[str, Any]:
    """Create, update, and delete product reviews in one batch request."""

    if isinstance(batch_data, ProductReviewBatchRequest):
        data = batch_data.model_dump(exclude_unset=True)
    elif isinstance(batch_data, dict):
        data = batch_data
    else:
        raise ValueError("Batch data must be a dictionary or ProductReviewBatchRequest.")

    allowed_operations = {"create", "update", "delete"}

    if not isinstance(data, dict):
        raise ValueError("Batch data must be a dictionary.")

    if not data:
        raise ValueError("At least one batch operation must be provided.")

    if set(data) - allowed_operations:
        raise ValueError("Batch data contains unsupported operations.")

    for operation in allowed_operations:
        records = data.get(operation, [])

        if not isinstance(records, list):
            raise ValueError(f"Batch '{operation}' must be a list.")

        if len(records) > 100:
            raise ValueError("A batch operation cannot contain more than 100 records.")

        if operation == "create":
            for record in records:
                _validate_review_data(record, creating=True)

        elif operation == "update":
            for record in records:
                if not isinstance(record, dict):
                    raise ValueError("Each update record must be a dictionary.")

                _validate_review_id(record.get("id"))

                update_data = {
                    key: value
                    for key, value in record.items()
                    if key != "id"
                }

                _validate_review_data(update_data)

        elif operation == "delete":
            for review_id in records:
                _validate_review_id(review_id)

    if not any(data.get(operation, []) for operation in allowed_operations):
        raise ValueError("At least one batch operation must contain a record.")

    return client.request(
        "POST",
        f"{ENDPOINT}/batch",
        data=data,
    )