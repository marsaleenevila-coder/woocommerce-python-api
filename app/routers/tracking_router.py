from fastapi import APIRouter, Depends, HTTPException, Path

from api_client import WooCommerceClient, WooCommerceAPIError
from app.core.dependencies import get_woocommerce_client
from app.services.tracking_service import retrieve_order_tracking


router = APIRouter(
    prefix="/api/v1/tracking",
    tags=["Shipment Tracking"],
)


@router.get("/orders/{order_id}")
def get_order_tracking(
    order_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Retrieve shipment tracking details for a WooCommerce order."""

    try:
        return retrieve_order_tracking(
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
