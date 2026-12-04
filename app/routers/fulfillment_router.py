from fastapi import APIRouter, Depends, HTTPException, Path, Query

from api_client import WooCommerceClient, WooCommerceAPIError
from app.core.dependencies import get_woocommerce_client
from app.schemas.fulfillment_schema import (
    FulfillmentCreateRequest,
    FulfillmentImportRequest,
    FulfillmentMetadataUpdateRequest,
    TrackingLookupRequest,
)
from app.services.fulfillment_service import preview_order_fulfillment
from app.services.fulfillment_manager_service import get_fulfillment_manager
from fulfillments import FulfillmentManager


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Order Fulfillment"],
)


# --------------------------------------------------
# EXISTING ORDER FULFILLMENT PREVIEW
# --------------------------------------------------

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


# --------------------------------------------------
# FULFILLMENT LIST
# --------------------------------------------------

@router.get("/{order_id}/fulfillments")
def list_fulfillments(
    order_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """List all fulfillments associated with an order."""

    try:
        return manager.list_fulfillments(order_id)

    except WooCommerceAPIError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error),
        ) from error


# --------------------------------------------------
# TRACKING NUMBER LOOKUP
# Define before the dynamic fulfillment ID route.
# --------------------------------------------------

@router.post("/{order_id}/fulfillments/lookup")
def lookup_tracking_number(
    request: TrackingLookupRequest,
    order_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Look up a tracking number through WooCommerce."""

    try:
        return manager.lookup_tracking_number(
            order_id,
            request.tracking_number,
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


# --------------------------------------------------
# RETRIEVE ONE FULFILLMENT
# --------------------------------------------------

@router.get("/{order_id}/fulfillments/{fulfillment_id}")
def retrieve_fulfillment(
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Retrieve one fulfillment."""

    try:
        return manager.retrieve_fulfillment(
            order_id,
            fulfillment_id,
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


# --------------------------------------------------
# CREATE FULFILLMENT
# --------------------------------------------------

@router.post("/{order_id}/fulfillments")
def create_fulfillment(
    request: FulfillmentCreateRequest,
    order_id: int = Path(..., gt=0),
    confirm: bool = Query(False),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Create a fulfillment after explicit confirmation."""

    try:
        return manager.create_fulfillment(
            order_id,
            request.model_dump(exclude_unset=True),
            confirm=confirm,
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


# --------------------------------------------------
# UPDATE FULFILLMENT
# --------------------------------------------------

@router.put("/{order_id}/fulfillments/{fulfillment_id}")
def update_fulfillment(
    request: FulfillmentCreateRequest,
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    confirm: bool = Query(False),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Update an existing fulfillment after confirmation."""

    try:
        return manager.update_fulfillment(
            order_id,
            fulfillment_id,
            request.model_dump(exclude_unset=True),
            confirm=confirm,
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


# --------------------------------------------------
# DELETE FULFILLMENT
# --------------------------------------------------

@router.delete("/{order_id}/fulfillments/{fulfillment_id}")
def delete_fulfillment(
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    confirm: bool = Query(False),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Delete a fulfillment after explicit confirmation."""

    try:
        return manager.delete_fulfillment(
            order_id,
            fulfillment_id,
            confirm=confirm,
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


# --------------------------------------------------
# GET FULFILLMENT METADATA
# --------------------------------------------------

@router.get(
    "/{order_id}/fulfillments/{fulfillment_id}/metadata"
)
def get_fulfillment_metadata(
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Retrieve fulfillment metadata."""

    try:
        return manager.get_fulfillment_metadata(
            order_id,
            fulfillment_id,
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


# --------------------------------------------------
# UPDATE FULFILLMENT METADATA
# --------------------------------------------------

@router.put(
    "/{order_id}/fulfillments/{fulfillment_id}/metadata"
)
def update_fulfillment_metadata(
    request: FulfillmentMetadataUpdateRequest,
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Update one fulfillment metadata value."""

    try:
        return manager.update_fulfillment_metadata(
            order_id,
            fulfillment_id,
            request.metadata_key,
            request.metadata_value,
            confirm=request.confirm,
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


# --------------------------------------------------
# DELETE FULFILLMENT METADATA
# --------------------------------------------------

@router.delete(
    "/{order_id}/fulfillments/{fulfillment_id}/metadata"
)
def delete_fulfillment_metadata(
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    metadata_key: str = Query(..., min_length=1),
    confirm: bool = Query(False),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Delete fulfillment metadata after confirmation."""

    try:
        return manager.delete_fulfillment_metadata(
            order_id,
            fulfillment_id,
            metadata_key,
            confirm=confirm,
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


# --------------------------------------------------
# GET FULFILLMENT TRACKING DETAILS
# --------------------------------------------------

@router.get(
    "/{order_id}/fulfillments/{fulfillment_id}/tracking"
)
def get_fulfillment_tracking(
    order_id: int = Path(..., gt=0),
    fulfillment_id: int = Path(..., gt=0),
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Retrieve tracking details from fulfillment metadata."""

    try:
        return manager.get_tracking_details(
            order_id,
            fulfillment_id,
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


# --------------------------------------------------
# PREPARE FULFILLMENT IMPORT
# --------------------------------------------------

@router.post("/fulfillments/import/prepare")
def prepare_fulfillment_import(
    request: FulfillmentImportRequest,
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Validate fulfillment import records without API writes."""

    try:
        records = [
            record.model_dump()
            for record in request.records
        ]

        return manager.prepare_fulfillment_import(records)

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error


# --------------------------------------------------
# IMPORT FULFILLMENTS
# --------------------------------------------------

@router.post("/fulfillments/import")
def import_fulfillments(
    request: FulfillmentImportRequest,
    manager: FulfillmentManager = Depends(get_fulfillment_manager),
):
    """Import fulfillment records after explicit confirmation."""

    try:
        records = [
            record.model_dump()
            for record in request.records
        ]

        return manager.import_fulfillments(
            records,
            confirm=request.confirm,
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
