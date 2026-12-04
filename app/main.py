from fastapi import FastAPI

from app.routers import (
    fulfillment_router,
    validation_router,
    digital_download_router,
    tracking_router,
    product_router,
    order_router,
    refund_router,
    attribute_router,
    attribute_term_router,
    category_router,
    custom_field_router,
    shipping_class_router,
    product_tag_router,
    product_review_router,
)


app = FastAPI(
    title="Norevia WooCommerce API",
    description=(
        "REST API for Norevia Technologies "
        "store management, products, orders, "
        "fulfillment, shipment tracking, "
        "downloads, and refunds."
    ),
    version="1.0.0",
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Norevia WooCommerce API",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
    }


# PRODUCT ROUTER
app.include_router(product_router.router)

# PRODUCT ATTRIBUTE
app.include_router(attribute_router.router)

# PRODUCT ATTRIBUTE TERMS
app.include_router(attribute_term_router.router)

# PRODUCT CATEGORY
app.include_router(category_router.router)

# PRODUCT CUSTOM FIELD
app.include_router(custom_field_router.router)

# PRODUCT SHIPPING
app.include_router(shipping_class_router.router)

# PRODUCT TAG
app.include_router(product_tag_router.router)

# PRODUCT REVIEWS
app.include_router(product_review_router.router)

# ORDER ROUTER
app.include_router(order_router.router)

# ORDER REFUND ROUTER
app.include_router(refund_router.router)

# ORDER FULFILLMENT
app.include_router(fulfillment_router.router)

# ORDER VALIDATION
app.include_router(validation_router.router)

# DIGITAL DOWNLOAD PERMISSION
app.include_router(digital_download_router.router)

# SHIPMENT TRACKING
app.include_router(tracking_router.router)
