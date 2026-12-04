from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from api_client import WooCommerceClient, WooCommerceAPIError

from app.core.dependencies import get_woocommerce_client

from app.schemas.product_review_schema import (
    ProductReviewCreate,
    ProductReviewUpdate,
    ProductReviewResponse,
    ProductReviewListResponse,
    ProductReviewBatchRequest,
    ProductReviewBatchResponse,
    ProductReviewDeleteResponse,
)

from app.services.product_review_service import (
    list_product_reviews,
    retrieve_product_review,
    create_product_review,
    update_product_review,
    delete_product_review,
    batch_product_reviews,
)


router = APIRouter(
    prefix="/api/v1/products/reviews",
    tags=["Product Reviews"],
)


def handle_review_error(exc: Exception) -> None:
    """Convert service errors into appropriate HTTP responses."""

    if isinstance(exc, WooCommerceAPIError):
        raise HTTPException(
            status_code=exc.status_code or 502,
            detail=str(exc),
        ) from exc

    if isinstance(exc, ValueError):
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    raise exc


@router.get(
    "",
    response_model=ProductReviewListResponse,
    summary="List product reviews",
)
def get_product_reviews(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    product: int | None = Query(None, gt=0),
    status: str | None = Query(None),
    reviewer: str | None = Query(None),
    reviewer_email: str | None = Query(None),
    search: str | None = Query(None),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Retrieve product reviews with pagination and filters."""

    filters = {
        key: value
        for key, value in {
            "product": product,
            "status": status,
            "reviewer": reviewer,
            "reviewer_email": reviewer_email,
            "search": search,
        }.items()
        if value is not None
    }

    try:
        return list_product_reviews(
            client=client,
            page=page,
            per_page=per_page,
            **filters,
        )
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)


@router.get(
    "/{review_id}",
    response_model=ProductReviewResponse,
    summary="Retrieve a product review",
)
def get_product_review(
    review_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Retrieve a single product review by ID."""

    try:
        return retrieve_product_review(client, review_id)
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)


@router.post(
    "",
    response_model=ProductReviewResponse,
    status_code=201,
    summary="Create a product review",
)
def post_product_review(
    review_data: ProductReviewCreate,
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Create a new product review."""

    try:
        return create_product_review(client, review_data)
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)


@router.put(
    "/{review_id}",
    response_model=ProductReviewResponse,
    summary="Update a product review",
)
def put_product_review(
    review_data: ProductReviewUpdate,
    review_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Update an existing product review."""

    try:
        return update_product_review(
            client,
            review_id,
            review_data,
        )
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)


@router.delete(
    "/{review_id}",
    response_model=ProductReviewDeleteResponse,
    summary="Permanently delete a product review",
)
def remove_product_review(
    review_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Permanently delete a product review."""

    try:
        return delete_product_review(client, review_id)
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)


@router.post(
    "/batch",
    response_model=ProductReviewBatchResponse,
    summary="Batch create, update, and delete product reviews",
)
def post_product_review_batch(
    batch_data: ProductReviewBatchRequest,
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Perform batch operations on product reviews."""

    try:
        return batch_product_reviews(client, batch_data)
    except (WooCommerceAPIError, ValueError) as exc:
        handle_review_error(exc)