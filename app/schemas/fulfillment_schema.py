from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FulfillmentCreateRequest(BaseModel):
    """Request to create or update a fulfillment."""

    model_config = ConfigDict(extra="allow")

    status: str | None = None
    is_fulfilled: bool | None = None
    meta_data: list[dict[str, Any]] = Field(...)


class FulfillmentMetadataUpdateRequest(BaseModel):
    """Request to update one fulfillment metadata value."""

    metadata_key: str = Field(..., min_length=1)
    metadata_value: Any
    confirm: bool = False


class FulfillmentImportRecord(BaseModel):
    """One fulfillment record for bulk import."""

    order_id: int = Field(..., gt=0)
    fulfillment: FulfillmentCreateRequest


class FulfillmentImportRequest(BaseModel):
    """Request to prepare or import multiple fulfillments."""

    records: list[FulfillmentImportRecord]
    confirm: bool = False


class TrackingLookupRequest(BaseModel):
    """Request to look up a shipment tracking number."""

    tracking_number: str = Field(..., min_length=1)
