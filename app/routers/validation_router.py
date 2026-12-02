from fastapi import APIRouter, Depends, HTTPException, Path

from api_client import WooCommerceClient, WooCommerceAPIError

from app.core.dependencies import get_woocommerce_client

from app.services.order_validation_service import (
    validate_order_for_processing,
)


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Order Validation"],
)


@router.get("/{order_id}/fulfillment/validate")
def validate_order(
    order_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Validate an order before fulfillment processing."""

    try:
        return validate_order_for_processing(
            client=client,
            order_id=order_id,
        )

    except WooCommerceAPIError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error),
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
