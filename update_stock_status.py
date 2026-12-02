from api_client import WooCommerceClient, WooCommerceAPIError


EXPECTED_PRODUCT_COUNT = 50
PER_PAGE = 100


def get_published_products(client: WooCommerceClient) -> list:
    """Retrieve all published WooCommerce products."""

    response = client.request(
        method="GET",
        endpoint="products",
        params={
            "status": "publish",
            "per_page": PER_PAGE,
            "page": 1,
            "orderby": "id",
            "order": "asc",
        },
    )

    if not isinstance(response, list):
        raise WooCommerceAPIError(
            "Invalid response while retrieving products."
        )

    return sorted(response, key=lambda product: product["id"])


def assign_stock_status(index: int) -> str:
    """Alternate stock status between products."""

    if index % 2 == 0:
        return "instock"

    return "outofstock"


def update_product_stock(
    client: WooCommerceClient,
    product_id: int,
    stock_status: str,
) -> dict:
    """Update an individual product's stock status."""

    if stock_status not in {"instock", "outofstock"}:
        raise ValueError("Invalid stock status.")

    response = client.request(
        method="PUT",
        endpoint=f"products/{product_id}",
        data={
            "stock_status": stock_status,
        },
    )

    if not isinstance(response, dict) or "id" not in response:
        raise WooCommerceAPIError(
            f"Failed to update product ID {product_id}."
        )

    return response


def verify_stock_status(client: WooCommerceClient) -> list:
    """Retrieve products again to verify stock updates."""

    return get_published_products(client)

def inspect_published_products(client):
    products = get_published_products(client)

    print(f"\nTotal published products: {len(products)}")
    print("\nPRODUCT LIST")
    print("-" * 100)

    for index, product in enumerate(products, start=1):
        print(
            f"{index:02}. "
            f"ID: {product.get('id')} | "
            f"SKU: {product.get('sku') or 'N/A'} | "
            f"Name: {product.get('name')}"
        )

def main():
    try:
        client = WooCommerceClient()

        print("\nConnecting to WooCommerce...")
        print("Connection successful!")

        inspect_published_products(client)

    except (WooCommerceAPIError, ValueError, RuntimeError) as error:
        print(f"\nError: {error}")

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")

if __name__ == "__main__":
    main()