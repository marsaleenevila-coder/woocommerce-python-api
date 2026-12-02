from fastapi import APIRouter, Depends, HTTPException, Path

from api_client import WooCommerceClient, WooCommerceAPIError

from app.core.dependencies import get_woocommerce_client

from app.services.digital_download_service import (
    verify_digital_download_permissions,
)


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Digital Download Verification"],
)


@router.get("/{order_id}/downloads/verify")
def verify_order_downloads(
    order_id: int = Path(..., gt=0),
    client: WooCommerceClient = Depends(get_woocommerce_client),
):
    """Verify downloadable product permissions for an order."""

    try:
        return verify_digital_download_permissions(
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
