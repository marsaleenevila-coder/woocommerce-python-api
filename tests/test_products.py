import pytest

from products import (
    get_products,
    search_products_by_name,
    search_products_by_sku,
    display_product_details,
    display_product_downloads_and_images,
    display_product_brands_and_attributes,
    display_product_metadata,
    get_product_by_id,
    create_product,
    update_product,
    duplicate_product,
    delete_product,
    batch_update_products,
)

from api_client import WooCommerceAPIError

class MockWooCommerceClient:
    """Mock client to test product operations without API requests."""

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def request(self, method, endpoint, params=None, data=None):
        self.calls.append({
            "method": method,
            "endpoint": endpoint,
            "params": params,
        })

        if not self.responses:
            raise AssertionError("No mock response available.")

        return self.responses.pop(0)


def test_get_products_with_pagination():
    client = MockWooCommerceClient([
        [{"id": 1}, {"id": 2}],
        [{"id": 3}],
    ])

    result = get_products(client, per_page=2)

    assert len(result) == 3
    assert [product["id"] for product in result] == [1, 2, 3]
    assert len(client.calls) == 2
    assert client.calls[0]["params"]["page"] == 1
    assert client.calls[1]["params"]["page"] == 2
    assert client.calls[0]["params"]["status"] == "publish"


def test_get_products_returns_empty_list():
    client = MockWooCommerceClient([[]])

    result = get_products(client)

    assert result == []
    assert len(client.calls) == 1


def test_get_products_rejects_invalid_response():
    client = MockWooCommerceClient([
        {"message": "Invalid response"}
    ])

    with pytest.raises(WooCommerceAPIError):
        get_products(client)


def test_search_products_by_name():
    client = MockWooCommerceClient([
        [{"id": 1, "name": "Python Automation Scripts Bundle"}]
    ])

    result = search_products_by_name(
        client,
        "  Python Automation  "
    )

    assert len(result) == 1
    assert result[0]["name"] == "Python Automation Scripts Bundle"
    assert client.calls[0]["params"]["search"] == "Python Automation"


def test_search_products_by_name_rejects_empty_input():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError, match="Product name cannot be empty"):
        search_products_by_name(client, "   ")

    assert client.calls == []


def test_search_products_by_sku():
    client = MockWooCommerceClient([
        [{"id": 2, "sku": "PY-AUTO-001"}]
    ])

    result = search_products_by_sku(
        client,
        "  PY-AUTO-001  "
    )

    assert len(result) == 1
    assert result[0]["sku"] == "PY-AUTO-001"
    assert client.calls[0]["params"]["sku"] == "PY-AUTO-001"


def test_search_products_by_sku_rejects_empty_input():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError, match="Product SKU cannot be empty"):
        search_products_by_sku(client, "   ")

    assert client.calls == []


def test_search_products_rejects_invalid_response():
    client = MockWooCommerceClient([
        {"message": "Invalid response"}
    ])

    with pytest.raises(WooCommerceAPIError):
        search_products_by_name(client, "Python")

    client = MockWooCommerceClient([
        {"message": "Invalid response"}
    ])

    with pytest.raises(WooCommerceAPIError):
        search_products_by_sku(client, "PY-AUTO-001")

@pytest.mark.parametrize(
    "per_page",
    [0, -1, 101, 1.5, "10", True, False],
)
def test_get_products_rejects_invalid_per_page(per_page):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError, match="per_page"):
        get_products(client, per_page=per_page)

    assert client.calls == []

def test_display_product_details(capsys):
    product = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "slug": "python-automation-scripts-bundle",
        "sku": "PY-AUTO-001",
        "type": "simple",
        "status": "publish",
        "featured": True,
        "catalog_visibility": "visible",
        "permalink": "http://localhost:8080/product/python-automation-scripts-bundle/",
        "regular_price": "999",
        "sale_price": "799",
        "price": "799",
        "on_sale": True,
        "manage_stock": True,
        "stock_quantity": 10,
        "stock_status": "instock",
        "backorders": "no",
        "sold_individually": False,
        "weight": "0.5",
        "dimensions": {
            "length": "10",
            "width": "5",
            "height": "2",
        },
        "shipping_class_id": 0,
        "categories": [
            {"id": 1, "name": "Software"}
        ],
        "tags": [
            {"id": 2, "name": "Python"}
        ],
    }

    display_product_details(product)

    output = capsys.readouterr().out

    assert "Python Automation Scripts Bundle" in output
    assert "PY-AUTO-001" in output
    assert "Sale Price" in output
    assert "799" in output
    assert "Software" in output
    assert "Python" in output
    assert "Length: 10" in output
    assert "In Stock" in output

def test_display_product_downloads_and_images(capsys):
    product = {
        "id": 500,
        "downloadable": True,
        "download_limit": 5,
        "download_expiry": 30,
        "downloads": [
            {
                "id": "download-001",
                "name": "Python Scripts ZIP",
                "file": "https://example.com/python-scripts.zip",
            }
        ],
        "images": [
            {
                "id": 101,
                "name": "Python Scripts Product Image",
                "src": "https://example.com/python-scripts.png",
                "alt": "Python automation scripts",
            }
        ],
    }

    display_product_downloads_and_images(product)

    output = capsys.readouterr().out

    assert "PRODUCT DOWNLOADS" in output
    assert "Python Scripts ZIP" in output
    assert "python-scripts.zip" in output
    assert "Download Limit" in output
    assert "PRODUCT IMAGES" in output
    assert "Python Scripts Product Image" in output
    assert "python-scripts.png" in output
    assert "Python automation scripts" in output

def test_display_product_brands_and_attributes(capsys):
    product = {
        "brands": [
            {
                "id": 5,
                "name": "Norevia",
                "slug": "norevia",
            }
        ],
        "attributes": [
            {
                "id": 1,
                "name": "Language",
                "position": 0,
                "visible": True,
                "variation": False,
                "options": ["Python"],
            }
        ],
        "default_attributes": [
            {
                "id": 1,
                "name": "Language",
                "option": "Python",
            }
        ],
    }

    display_product_brands_and_attributes(product)

    output = capsys.readouterr().out

    assert "Norevia" in output
    assert "Brand ID" in output
    assert "Language" in output
    assert "Python" in output
    assert "PRODUCT BRANDS" in output
    assert "PRODUCT ATTRIBUTES" in output
    assert "DEFAULT ATTRIBUTES" in output

def test_display_product_metadata(capsys):
    product = {
        "meta_data": [
            {
                "id": 101,
                "key": "_product_version",
                "value": "1.0",
            },
            {
                "id": 102,
                "key": "_software_platform",
                "value": "Windows",
            },
        ]
    }

    display_product_metadata(product)

    output = capsys.readouterr().out

    assert "PRODUCT METADATA" in output
    assert "_product_version" in output
    assert "1.0" in output
    assert "_software_platform" in output
    assert "Windows" in output
    assert "Metadata ID" in output

def test_get_product_by_id():
    product = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "sku": "PY-AUTO-001",
        "regular_price": "799",
        "sale_price": "",
        "price": "799",
    }

    client = MockWooCommerceClient([product])

    result = get_product_by_id(client, 387)

    assert result == product
    assert client.calls == [
        {
            "method": "GET",
            "endpoint": "products/387",
            "params": None,
        }
    ]


def test_get_product_by_id_rejects_invalid_id():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        get_product_by_id(client, 0)


def test_get_product_by_id_rejects_invalid_response():
    client = MockWooCommerceClient(["invalid response"])

    with pytest.raises(WooCommerceAPIError):
        get_product_by_id(client, 387)


def test_create_product():
    product_data = {
        "name": "Python Automation Scripts Bundle",
        "type": "simple",
        "regular_price": "799",
        "sale_price": "",
        "sku": "PY-AUTO-002",
        "status": "draft",
    }

    created_product = {
        "id": 500,
        **product_data,
    }

    client = MockWooCommerceClient([created_product])

    result = create_product(client, product_data)

    assert result == created_product
    assert client.calls == [
        {
            "method": "POST",
            "endpoint": "products",
            "params": None,
        }
    ]


def test_create_product_rejects_invalid_data():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        create_product(client, "invalid")


@pytest.mark.parametrize(
    "product_data",
    [
        {},
        {"name": ""},
        {"name": "   "},
        {"name": 123},
    ],
)
def test_create_product_rejects_invalid_name(product_data):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        create_product(client, product_data)


def test_create_product_rejects_invalid_response():
    product_data = {
        "name": "Test Product",
        "type": "simple",
    }

    client = MockWooCommerceClient([["invalid response"]])

    with pytest.raises(WooCommerceAPIError):
        create_product(client, product_data)


def test_create_product_rejects_response_without_id():
    product_data = {
        "name": "Test Product",
        "type": "simple",
    }

    client = MockWooCommerceClient([{"name": "Test Product"}])

    with pytest.raises(WooCommerceAPIError):
        create_product(client, product_data)


def test_update_product():
    product_id = 387

    product_data = {
        "name": "Python Automation Scripts Bundle - Updated",
        "regular_price": "899",
        "sale_price": "799",
        "stock_quantity": 25,
        "stock_status": "instock",
    }

    updated_product = {
        "id": product_id,
        **product_data,
    }

    client = MockWooCommerceClient([updated_product])

    result = update_product(client, product_id, product_data)

    assert result == updated_product
    assert client.calls == [
        {
            "method": "PUT",
            "endpoint": "products/387",
            "params": None,
        }
    ]


@pytest.mark.parametrize(
    "product_id",
    [0, -1, 1.5, "387", True, False],
)
def test_update_product_rejects_invalid_id(product_id):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        update_product(client, product_id, {"name": "Updated Product"})


@pytest.mark.parametrize(
    "product_data",
    [None, "invalid", [], {}],
)
def test_update_product_rejects_invalid_data(product_data):
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        update_product(client, 387, product_data)


def test_update_product_rejects_invalid_response():
    client = MockWooCommerceClient(["invalid response"])

    with pytest.raises(WooCommerceAPIError):
        update_product(client, 387, {"name": "Updated Product"})


def test_update_product_rejects_unexpected_product_id():
    client = MockWooCommerceClient([
        {"id": 999, "name": "Updated Product"}
    ])

    with pytest.raises(WooCommerceAPIError):
        update_product(client, 387, {"name": "Updated Product"})

def test_duplicate_product():
    original_product_id = 387

    mock_response = {
        "id": 500,
        "name": "Python Automation Scripts Bundle (Copy)",
        "type": "simple",
    }

    client = MockWooCommerceClient([mock_response])

    result = duplicate_product(client, original_product_id)

    assert result == mock_response
    assert client.calls == [
        {
            "method": "POST",
            "endpoint": "products/387/duplicate",
            "params": None,
        }
    ]

def test_delete_product():
    mock_response = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "type": "simple",
    }

    client = MockWooCommerceClient([mock_response])

    result = delete_product(client, 387)

    assert result == mock_response
    assert client.calls == [
        {
            "method": "DELETE",
            "endpoint": "products/387",
            "params": {"force": False},
        }
    ]


def test_delete_product_permanently():
    mock_response = {
        "id": 387,
        "name": "Python Automation Scripts Bundle",
        "type": "simple",
    }

    client = MockWooCommerceClient([mock_response])

    result = delete_product(client, 387, force=True)

    assert result == mock_response
    assert client.calls == [
        {
            "method": "DELETE",
            "endpoint": "products/387",
            "params": {"force": True},
        }
    ]


def test_delete_product_rejects_invalid_id():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        delete_product(client, 0)

    assert client.calls == []


def test_batch_update_products():
    batch_data = {
        "create": [
            {"name": "New Product", "regular_price": "999"}
        ],
        "update": [
            {"id": 387, "regular_price": "899"}
        ],
        "delete": [
            {"id": 384}
        ],
    }

    mock_response = {
        "create": [{"id": 501, "name": "New Product"}],
        "update": [{"id": 387, "regular_price": "899"}],
        "delete": [{"id": 384, "name": "FastAPI Authentication Starter Kit"}],
    }

    client = MockWooCommerceClient([mock_response])

    result = batch_update_products(client, batch_data)

    assert result == mock_response
    assert client.calls == [
        {
            "method": "POST",
            "endpoint": "products/batch",
            "params": None,
        }
    ]


def test_batch_update_products_rejects_invalid_data():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        batch_update_products(client, None)

    assert client.calls == []


def test_batch_update_products_rejects_empty_data():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        batch_update_products(client, {})

    assert client.calls == []


def test_batch_update_products_rejects_invalid_operation():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        batch_update_products(
            client,
            {"invalid": [{"id": 387}]},
        )

    assert client.calls == []


def test_batch_update_products_rejects_invalid_product_id():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        batch_update_products(
            client,
            {"update": [{"id": 0, "regular_price": "899"}]},
        )

    assert client.calls == []


def test_batch_update_products_rejects_invalid_create_name():
    client = MockWooCommerceClient([])

    with pytest.raises(ValueError):
        batch_update_products(
            client,
            {"create": [{"name": "   "}]},
        )

    assert client.calls == []


def test_batch_update_products_rejects_invalid_response():
    client = MockWooCommerceClient([[]])

    with pytest.raises(WooCommerceAPIError):
        batch_update_products(
            client,
            {"update": [{"id": 387, "regular_price": "899"}]},
        )
