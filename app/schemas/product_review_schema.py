from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ReviewStatus = Literal[
    "approved",
    "hold",
    "spam",
    "unspam",
    "trash",
    "untrash",
]


class ProductReviewBase(BaseModel):
    """Common product review fields."""

    model_config = ConfigDict(extra="allow")

    product_id: int | None = Field(default=None, gt=0)
    status: ReviewStatus | None = None
    reviewer: str | None = None
    reviewer_email: str | None = None
    review: str | None = None
    rating: int | None = Field(default=None, ge=0, le=5)
    verified: bool | None = None


class ProductReviewCreate(ProductReviewBase):
    """Schema for creating a product review."""

    product_id: int = Field(..., gt=0)
    review: str = Field(..., min_length=1)


class ProductReviewUpdate(ProductReviewBase):
    """Schema for updating a product review."""

    pass


class ProductReviewResponse(ProductReviewBase):
    """WooCommerce product review response."""

    id: int
    product_id: int
    date_created: str | None = None
    date_created_gmt: str | None = None
    status: str | None = None
    reviewer: str | None = None
    reviewer_email: str | None = None
    review: str | None = None
    rating: int = 0
    verified: bool = False


class ProductReviewListResponse(BaseModel):
    """Paginated product review response."""

    model_config = ConfigDict(extra="allow")

    page: int
    per_page: int
    total: int
    total_pages: int
    items: list[ProductReviewResponse]


class ProductReviewBatchUpdate(BaseModel):
    """Schema for updating a review in a batch request."""

    id: int = Field(..., gt=0)

    product_id: int | None = Field(default=None, gt=0)
    status: ReviewStatus | None = None
    reviewer: str | None = None
    reviewer_email: str | None = None
    review: str | None = None
    rating: int | None = Field(default=None, ge=0, le=5)
    verified: bool | None = None


class ProductReviewBatchRequest(BaseModel):
    """Schema for batch create, update, and delete operations."""

    create: list[ProductReviewCreate] = Field(default_factory=list)
    update: list[ProductReviewBatchUpdate] = Field(default_factory=list)
    delete: list[int] = Field(default_factory=list)


class ProductReviewDeleteResponse(BaseModel):
    """Response after deleting a product review."""

    model_config = ConfigDict(extra="allow")

    deleted: bool
    previous: ProductReviewResponse | None = None


class ProductReviewBatchResponse(BaseModel):
    """Response for batch product review operations."""

    model_config = ConfigDict(extra="allow")

    create: list[ProductReviewResponse] = Field(default_factory=list)
    update: list[ProductReviewResponse] = Field(default_factory=list)
    delete: list[ProductReviewDeleteResponse] = Field(default_factory=list)
