from api_client import WooCommerceClient, WooCommerceAPIError


def main():
    client = WooCommerceClient()

    print("ORDER DOWNLOAD PERMISSION INSPECTION")
    print("------------------------------------")

    try:
        result = client.request_custom(
            namespace="wc-norevia/v1",
            endpoint="orders/483/download-permissions",
        )

        print(f"Order ID: {result.get('order_id')}")
        print(f"Order status: {result.get('order_status')}")
        print(f"Guest order: {result.get('guest_order')}")
        print(f"Permission count: {result.get('permission_count')}")
        print(f"Permissions found: {result.get('permissions_found')}")

        print("\nDOWNLOAD PERMISSIONS")
        print("--------------------")

        for permission in result.get("permissions", []):
            print(f"Product ID: {permission.get('product_id')}")
            print(f"Product: {permission.get('product_name')}")
            print(f"Download: {permission.get('download_name')}")
            print(
                "Downloads remaining: "
                f"{permission.get('downloads_remaining')}"
            )
            print(
                f"Expired: {permission.get('expired')}"
            )
            print()

    except WooCommerceAPIError as error:
        print(f"API error: {error}")
        print(f"HTTP status: {error.status_code}")


if __name__ == "__main__":
    main()
