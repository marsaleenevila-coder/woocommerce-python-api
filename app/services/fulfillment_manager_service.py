from fastapi import Depends

from api_client import WooCommerceClient
from app.core.dependencies import get_woocommerce_client
from fulfillments import FulfillmentManager


def get_fulfillment_manager(
    client: WooCommerceClient = Depends(get_woocommerce_client),
) -> FulfillmentManager:
    """Provide a fulfillment manager using the shared API client."""

    return FulfillmentManager(client=client)