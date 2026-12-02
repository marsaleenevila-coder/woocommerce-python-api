from api_client import WooCommerceClient, WooCommerceAPIError
from pagination import fetch_all_pages


def get_products(
    client: WooCommerceClient,
    per_page: int = 10
) -> list:
    """Retrieve all WooCommerce products using pagination."""

    if (
        isinstance(per_page, bool)
        or not isinstance(per_page, int)
        or per_page <= 0
        or per_page > 100
    ):
        raise ValueError(
            "per_page must be an integer between 1 and 100."
        )

    products = fetch_all_pages(
        client=client,
        endpoint="products",
        params={
            "status": "publish",
            "orderby": "id",
            "order": "asc",
        },
        per_page=per_page,
    )

    print(f"\nTotal products retrieved: {len(products)}")

    return products

def display_products(products: list) -> None:
    """Display WooCommerce products."""

    if not products:
        print("\nNo products found.")
        return

    print("\n" + "=" * 100)
    print("                    NOREVIA - PRODUCT CATALOGUE")
    print("=" * 100)

    for product in products:
        stock_status = product.get("stock_status", "N/A")

        if stock_status == "instock":
            stock_status = "In Stock"
        elif stock_status == "outofstock":
            stock_status = "Out of Stock"
        else:
            stock_status = "N/A"

        print(f"\nProduct ID      : {product.get('id')}")
        print(f"Product Name    : {product.get('name')}")
        print(f"SKU             : {product.get('sku') or 'N/A'}")
        print(f"Regular Price   : ₹{product.get('regular_price') or 'N/A'}")
        print(f"Sale Price      : ₹{product.get('sale_price') or 'N/A'}")
        print(f"Current Price   : ₹{product.get('price') or 'N/A'}")
        print(f"Stock Status    : {stock_status}")
        print("-" * 100)

    print(f"\nTotal products displayed: {len(products)}")

def _format_product_items(
    items: list,
    field: str = "name",
    fallback: str = "None",
) -> str:
    """Format names or other fields from WooCommerce product lists."""

    if not isinstance(items, list) or not items:
        return fallback

    values = []

    for item in items:
        if not isinstance(item, dict):
            continue

        value = item.get(field)

        if value is not None and str(value).strip():
            values.append(str(value).strip())

    return ", ".join(values) if values else fallback

def display_product_details(product: dict) -> None:
    """Display detailed WooCommerce product properties."""

    if not isinstance(product, dict):
        print("\nInvalid product data.")
        return

    # Categories and tags
    categories = _format_product_items(
        product.get("categories"),
        fallback="Uncategorized",
    )

    tags = _format_product_items(
        product.get("tags"),
        fallback="No tags assigned",
    )

    # Stock status
    stock_labels = {
        "instock": "In Stock",
        "outofstock": "Out of Stock",
        "onbackorder": "On Backorder",
    }

    stock_status = product.get("stock_status", "N/A")
    stock_status = stock_labels.get(stock_status, stock_status)

    # Dimensions
    dimensions = product.get("dimensions")

    if isinstance(dimensions, dict):
        length = dimensions.get("length") or "N/A"
        width = dimensions.get("width") or "N/A"
        height = dimensions.get("height") or "N/A"

        dimension_text = (
            f"Length: {length}, Width: {width}, Height: {height}"
        )
    else:
        dimension_text = "N/A"

    # General properties
    print("\n" + "=" * 90)
    print("                 NOREVIA - PRODUCT DETAILS")
    print("=" * 90)

    print("\nGENERAL INFORMATION")
    print(f"Product ID       : {product.get('id', 'N/A')}")
    print(f"Product Name     : {product.get('name') or 'N/A'}")
    print(f"Slug             : {product.get('slug') or 'N/A'}")
    print(f"SKU              : {product.get('sku') or 'Not assigned'}")
    print(f"Product Type     : {product.get('type', 'N/A')}")
    print(f"Product Status   : {product.get('status', 'N/A')}")
    print(f"Featured         : {product.get('featured', False)}")
    print(f"Catalog Visibility: {product.get('catalog_visibility', 'N/A')}")
    print(f"Permalink        : {product.get('permalink') or 'N/A'}")

    print("\nPRICING")
    print(f"Regular Price    : ₹{product.get('regular_price') or 'N/A'}")
    print(f"Sale Price       : ₹{product.get('sale_price') or 'N/A'}")
    print(f"Current Price    : ₹{product.get('price') or 'N/A'}")
    print(f"On Sale          : {product.get('on_sale', False)}")

    print("\nINVENTORY")
    print(f"Manage Stock     : {product.get('manage_stock', False)}")
    print(f"Stock Quantity   : {product.get('stock_quantity')}")
    print(f"Stock Status     : {stock_status}")
    print(f"Backorders       : {product.get('backorders', 'N/A')}")
    print(f"Sold Individually: {product.get('sold_individually', False)}")

    print("\nSHIPPING")
    print(f"Weight           : {product.get('weight') or 'N/A'}")
    print(f"Dimensions       : {dimension_text}")
    print(f"Shipping Class ID: {product.get('shipping_class_id', 'N/A')}")

    print("\nCLASSIFICATION")
    print(f"Categories       : {categories}")
    print(f"Tags             : {tags}")

    print("\n" + "=" * 90)

def display_product_downloads_and_images(product: dict) -> None:
    """Display downloadable files and product images."""

    if not isinstance(product, dict):
        print("\nInvalid product data.")
        return

    downloads = product.get("downloads", [])
    images = product.get("images", [])

    print("\n" + "=" * 90)
    print("             PRODUCT DOWNLOADS AND IMAGES")
    print("=" * 90)

    # Download properties
    print("\nPRODUCT DOWNLOADS")

    print(f"Downloadable     : {product.get('downloadable', False)}")
    print(f"Download Limit   : {product.get('download_limit', -1)}")
    print(f"Download Expiry  : {product.get('download_expiry', -1)}")

    if isinstance(downloads, list) and downloads:
        for index, download in enumerate(downloads, start=1):
            if not isinstance(download, dict):
                continue

            print(f"\nDownload {index}")
            print(f"Download ID      : {download.get('id') or 'N/A'}")
            print(f"Download Name    : {download.get('name') or 'N/A'}")
            print(f"Download File    : {download.get('file') or 'N/A'}")
    else:
        print("No downloadable files assigned.")

    # Product image properties
    print("\nPRODUCT IMAGES")

    if isinstance(images, list) and images:
        for index, image in enumerate(images, start=1):
            if not isinstance(image, dict):
                continue

            print(f"\nImage {index}")
            print(f"Image ID         : {image.get('id', 'N/A')}")
            print(f"Image Name       : {image.get('name') or 'N/A'}")
            print(f"Image URL        : {image.get('src') or 'N/A'}")
            print(f"Image Alt Text   : {image.get('alt') or 'N/A'}")
    else:
        print("No product images assigned.")

    print("\n" + "=" * 90)

def display_product_brands_and_attributes(product: dict) -> None:
    """Display product brands, attributes and default attributes."""

    if not isinstance(product, dict):
        print("\nInvalid product data.")
        return

    brands = product.get("brands", [])
    attributes = product.get("attributes", [])
    default_attributes = product.get("default_attributes", [])

    print("\n" + "=" * 90)
    print("             PRODUCT BRANDS AND ATTRIBUTES")
    print("=" * 90)

    # Brands
    print("\nPRODUCT BRANDS")

    if isinstance(brands, list) and brands:
        for index, brand in enumerate(brands, start=1):
            if not isinstance(brand, dict):
                continue

            print(f"\nBrand {index}")
            print(f"Brand ID         : {brand.get('id', 'N/A')}")
            print(f"Brand Name       : {brand.get('name') or 'N/A'}")
            print(f"Brand Slug       : {brand.get('slug') or 'N/A'}")
    else:
        print("No brands assigned.")

    # Product attributes
    print("\nPRODUCT ATTRIBUTES")

    if isinstance(attributes, list) and attributes:
        for index, attribute in enumerate(attributes, start=1):
            if not isinstance(attribute, dict):
                continue

            options = attribute.get("options", [])

            print(f"\nAttribute {index}")
            print(f"Attribute ID     : {attribute.get('id', 'N/A')}")
            print(f"Attribute Name   : {attribute.get('name') or 'N/A'}")
            print(f"Position         : {attribute.get('position', 'N/A')}")
            print(f"Visible          : {attribute.get('visible', False)}")
            print(f"Used for Variation: {attribute.get('variation', False)}")

            if isinstance(options, list):
                print(
                    f"Options          : "
                    f"{', '.join(str(option) for option in options) or 'None'}"
                )
            else:
                print("Options          : Invalid options data")
    else:
        print("No attributes assigned.")

    # Default attributes
    print("\nDEFAULT ATTRIBUTES")

    if isinstance(default_attributes, list) and default_attributes:
        for index, attribute in enumerate(default_attributes, start=1):
            if not isinstance(attribute, dict):
                continue

            print(f"\nDefault Attribute {index}")
            print(f"Attribute ID     : {attribute.get('id', 'N/A')}")
            print(f"Attribute Name   : {attribute.get('name') or 'N/A'}")
            print(f"Selected Option  : {attribute.get('option') or 'N/A'}")
    else:
        print("No default attributes assigned.")

    print("\n" + "=" * 90)

def display_product_metadata(product: dict) -> None:
    """Display custom product metadata."""

    if not isinstance(product, dict):
        print("\nInvalid product data.")
        return

    metadata = product.get("meta_data", [])

    print("\n" + "=" * 90)
    print("                     PRODUCT METADATA")
    print("=" * 90)

    if not isinstance(metadata, list) or not metadata:
        print("No custom metadata available.")
        print("=" * 90)
        return

    for index, item in enumerate(metadata, start=1):
        if not isinstance(item, dict):
            continue

        print(f"\nMetadata {index}")
        print(f"Metadata ID      : {item.get('id', 'N/A')}")
        print(f"Key              : {item.get('key') or 'N/A'}")
        print(f"Value            : {item.get('value', 'N/A')}")

    print("\n" + "=" * 90)

def get_product_by_id(
    client: WooCommerceClient,
    product_id: int,
) -> dict:
    """Retrieve a single WooCommerce product by ID."""

    if (
        isinstance(product_id, bool)
        or not isinstance(product_id, int)
        or product_id <= 0
    ):
        raise ValueError("Product ID must be a positive integer.")

    product = client.request(
        method="GET",
        endpoint=f"products/{product_id}",
    )

    if not isinstance(product, dict):
        raise WooCommerceAPIError(
            "Invalid response while retrieving product."
        )

    if "id" not in product:
        raise WooCommerceAPIError(
            "Product response does not contain an ID."
        )

    print("\nProduct retrieved successfully.")

    return product


def create_product(
    client: WooCommerceClient,
    product_data: dict,
) -> dict:
    """Create a new WooCommerce product."""

    if not isinstance(product_data, dict):
        raise ValueError("Product data must be a dictionary.")

    if not product_data:
        raise ValueError("Product data cannot be empty.")

    product_name = product_data.get("name")

    if not isinstance(product_name, str) or not product_name.strip():
        raise ValueError("Product name is required.")

    response = client.request(
        method="POST",
        endpoint="products",
        data=product_data,
    )

    if not isinstance(response, dict):
        raise WooCommerceAPIError(
            "Invalid response while creating product."
        )

    if "id" not in response:
        raise WooCommerceAPIError(
            "Product creation response does not contain an ID."
        )

    print(
        f"\nProduct created successfully. "
        f"Product ID: {response['id']}"
    )

    return response


def update_product(
    client: WooCommerceClient,
    product_id: int,
    product_data: dict,
) -> dict:
    """Update an existing WooCommerce product."""

    if (
        isinstance(product_id, bool)
        or not isinstance(product_id, int)
        or product_id <= 0
    ):
        raise ValueError("Product ID must be a positive integer.")

    if not isinstance(product_data, dict):
        raise ValueError("Product data must be a dictionary.")

    if not product_data:
        raise ValueError("Product data cannot be empty.")

    response = client.request(
        method="PUT",
        endpoint=f"products/{product_id}",
        data=product_data,
    )

    if not isinstance(response, dict):
        raise WooCommerceAPIError(
            "Invalid response while updating product."
        )

    if response.get("id") != product_id:
        raise WooCommerceAPIError(
            "Updated product response has an unexpected product ID."
        )

    print(f"\nProduct {product_id} updated successfully.")

    return response

def search_products_by_name(
    client: WooCommerceClient,
    name: str
) -> list:
    """
    Search published products by product name only.

    Tags, categories, descriptions and SKU are not
    considered valid matches.
    """

    if not name or not name.strip():
        raise ValueError("Product name cannot be empty.")

    search_term = name.strip().casefold()

    matching_products = []
    page = 1
    per_page = 100

    while True:
        response = client.request(
            method="GET",
            endpoint="products",
            params={
                "status": "publish",
                "search": name.strip(),
                "page": page,
                "per_page": per_page,
            },
        )

        if not isinstance(response, list):
            raise WooCommerceAPIError(
                "Invalid API response: expected a list of products."
            )

        if not response:
            break

        # Match against product name only.
        for product in response:
            product_name = (
                product.get("name") or ""
            ).casefold()

            if search_term in product_name:
                matching_products.append(product)

        if len(response) < per_page:
            break

        page += 1

    return matching_products


def search_products_by_sku(
    client: WooCommerceClient,
    sku: str
) -> list:
    """Search published products using their exact SKU."""

    if not sku or not sku.strip():
        raise ValueError("Product SKU cannot be empty.")

    response = client.request(
        method="GET",
        endpoint="products",
        params={
            "status": "publish",
            "sku": sku.strip(),
            "per_page": 100,
        },
    )

    if not isinstance(response, list):
        raise WooCommerceAPIError(
            "Invalid API response: expected a list of products."
        )

    # Verify exact SKU matches.
    exact_matches = [
        product for product in response
        if (product.get("sku") or "").strip().casefold()
        == sku.strip().casefold()
    ]

    return exact_matches



def search_products_by_keyword(
    client: WooCommerceClient,
    keyword: str
) -> list:
    """
    Search published products by keyword across:
    - Product name
    - Product tags
    - Product categories
    - Product description
    - Short description
    """

    if not keyword or not keyword.strip():
        raise ValueError("Search keyword cannot be empty.")

    keyword = keyword.strip().casefold()

    # Retrieve all published products
    products = get_products(client, per_page=100)

    matching_products = []

    for product in products:

        product_name = product.get("name", "")
        description = product.get("description", "")
        short_description = product.get("short_description", "")

        tags = [
            tag.get("name", "")
            for tag in product.get("tags", [])
        ]

        categories = [
            category.get("name", "")
            for category in product.get("categories", [])
        ]

        searchable_content = [
            product_name,
            description,
            short_description,
            *tags,
            *categories,
        ]

        # Match keyword in any product field
        if any(
            keyword in str(value).casefold()
            for value in searchable_content
        ):
            matching_products.append(product)

    return matching_products


def update_product_stock_status(
    client: WooCommerceClient,
    product_id: int,
    stock_status: str,
) -> dict:
    """Update a product's stock status."""

    allowed_statuses = {"instock", "outofstock"}

    if stock_status not in allowed_statuses:
        raise ValueError(
            "Stock status must be instock or outofstock."
        )

    response = client.request(
        method="PUT",
        endpoint=f"products/{product_id}",
        data={"stock_status": stock_status},
    )

    if not isinstance(response, dict) or "id" not in response:
        raise WooCommerceAPIError(
            "Failed to update product stock status."
        )

    return response

def duplicate_product(
    client: WooCommerceClient,
    product_id: int,
) -> dict:
    """Duplicate an existing WooCommerce product."""

    if (
        isinstance(product_id, bool)
        or not isinstance(product_id, int)
        or product_id <= 0
    ):
        raise ValueError("Product ID must be a positive integer.")

    response = client.request(
        method="POST",
        endpoint=f"products/{product_id}/duplicate",
    )

    if not isinstance(response, dict):
        raise WooCommerceAPIError(
            "Invalid response while duplicating product."
        )

    if not isinstance(response.get("id"), int):
        raise WooCommerceAPIError(
            "Duplicate product response does not contain a valid ID."
        )

    print(
        f"\nProduct duplicated successfully."
        f"\nOriginal Product ID : {product_id}"
        f"\nNew Product ID      : {response['id']}"
        f"\nNew Product Name    : {response.get('name', 'N/A')}"
    )

    return response

def delete_product(
    client: WooCommerceClient,
    product_id: int,
    force: bool = False,
) -> dict:
    """Delete a WooCommerce product.

    By default, moves the product to the trash.
    If force=True, permanently deletes the product.
    """

    if (
        isinstance(product_id, bool)
        or not isinstance(product_id, int)
        or product_id <= 0
    ):
        raise ValueError("Product ID must be a positive integer.")

    if not isinstance(force, bool):
        raise ValueError("Force must be a boolean value.")

    response = client.request(
        method="DELETE",
        endpoint=f"products/{product_id}",
        params={"force": force},
    )

    if not isinstance(response, dict):
        raise WooCommerceAPIError(
            "Invalid response while deleting product."
        )

    if response.get("id") != product_id:
        raise WooCommerceAPIError(
            "Delete response does not match the requested product ID."
        )

    print(
        f"\nProduct deleted successfully."
        f"\nProduct ID : {product_id}"
        f"\nProduct Name : {response.get('name', 'N/A')}"
        f"\nPermanent Delete : {'Yes' if force else 'No (Moved to Trash)'}"
    )

    return response

def batch_update_products(
    client: WooCommerceClient,
    batch_data: dict,
) -> dict:
    """Create, update, or delete multiple WooCommerce products."""

    if not isinstance(batch_data, dict):
        raise ValueError("Batch data must be a dictionary.")

    if not batch_data:
        raise ValueError("Batch data cannot be empty.")

    allowed_operations = {"create", "update", "delete"}

    if not set(batch_data).issubset(allowed_operations):
        raise ValueError(
            "Batch data can only contain create, update, and delete."
        )

    for operation, items in batch_data.items():
        if not isinstance(items, list):
            raise ValueError(
                f"'{operation}' must contain a list."
            )

        if not items:
            raise ValueError(
                f"'{operation}' cannot contain an empty list."
            )

        for item in items:
            if not isinstance(item, dict):
                raise ValueError(
                    f"Every item in '{operation}' must be a dictionary."
                )

            if operation == "create":
                if not isinstance(item.get("name"), str) or not item["name"].strip():
                    raise ValueError(
                        "Every product being created must have a valid name."
                    )

            elif operation in {"update", "delete"}:
                product_id = item.get("id")

                if (
                    isinstance(product_id, bool)
                    or not isinstance(product_id, int)
                    or product_id <= 0
                ):
                    raise ValueError(
                        f"Every product in '{operation}' must have a valid positive ID."
                    )

    response = client.request(
        method="POST",
        endpoint="products/batch",
        data=batch_data,
    )

    if not isinstance(response, dict):
        raise WooCommerceAPIError(
            "Invalid response from WooCommerce batch operation."
        )

    for operation in allowed_operations:
        if operation in response and not isinstance(response[operation], list):
            raise WooCommerceAPIError(
                f"Invalid '{operation}' response from WooCommerce batch operation."
            )

    print("\nBatch product operation completed successfully.")

    for operation in allowed_operations:
        if operation in response:
            print(
                f"{operation.capitalize()}d products: "
                f"{len(response[operation])}"
            )

    return response