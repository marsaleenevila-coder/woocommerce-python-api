from fastapi import APIRouter, Depends, HTTPException, Path

from api_client import WooCommerceClient, WooCommerceAPIError
from app.core.dependencies import get_woocommerce_client
from app.services.fulfillment_service import preview_order_fulfillment


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Order Fulfillment"],
)


@router.get("/{order_id}/fulfillment/preview")
def get_fulfillment_preview(
    order_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Preview digital or physical order fulfillment."""

    try:
        return preview_order_fulfillment(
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
