import httpx

from oauthlib.oauth1 import (
    Client,
    SIGNATURE_HMAC_SHA1,
    SIGNATURE_TYPE_QUERY,
)

from config import (
    WC_CONSUMER_KEY,
    WC_CONSUMER_SECRET,
    WC_STORE_URL,
    WC_TIMEOUT,
    get_api_url,
    validate_config,
)

class WooCommerceAPIError(Exception):
    """Custom exception for WooCommerce API errors."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class WooCommerceClient:
    """HTTP client for communicating with WooCommerce REST API."""

    def __init__(self):
        validate_config()

        self.auth_client = Client(
            client_key=WC_CONSUMER_KEY,
            client_secret=WC_CONSUMER_SECRET,
            signature_method=SIGNATURE_HMAC_SHA1,
            signature_type=SIGNATURE_TYPE_QUERY,
        )

        self.timeout = WC_TIMEOUT

    def request(
        self,
        method: str,
        endpoint: str,
        params=None,
        data=None,
        return_metadata=False
    ):
        """Send an authenticated request and handle API errors."""

        try:
            # Build API URL
            url = get_api_url(endpoint)

            # Include query parameters before OAuth signing
            request_url = str(
                httpx.URL(url).copy_merge_params(params or {})
            )

            # Generate OAuth 1.0 HMAC-SHA1 signature
            signed_url, headers, _ = self.auth_client.sign(
                request_url,
                http_method=method.upper(),
                body=None,
                headers={},
            )

            # Send HTTP request
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(
                    method=method.upper(),
                    url=signed_url,
                    headers=headers,
                    json=data,
                )

            # Handle unsuccessful HTTP responses
            if response.is_error:
                self.handle_http_error(response)

            # Parse JSON response
            try:
                result = response.json()

            except ValueError as exc:
                raise WooCommerceAPIError(
                    "Invalid API response: "
                    "WooCommerce returned invalid JSON."
                ) from exc

            # Validate response structure
            if not isinstance(result, (list, dict)):
                raise WooCommerceAPIError(
                    "Invalid API response: "
                    "Expected a JSON list or dictionary."
                )

            # Return pagination metadata when requested
            if return_metadata:
                try:
                    total = int(response.headers.get("X-WP-Total", 0))
                    total_pages = int(
                        response.headers.get("X-WP-TotalPages", 0)
                    )
                except (TypeError, ValueError) as exc:
                    raise WooCommerceAPIError(
                        "Invalid pagination metadata received from WooCommerce."
                    ) from exc

                return {
                    "data": result,
                    "total": total,
                    "total_pages": total_pages
                }

            # Return normal response for existing CLI functions
            return result


        except httpx.TimeoutException as exc:
            raise WooCommerceAPIError(
                f"Network timeout: WooCommerce did not respond "
                f"within {self.timeout} seconds.",
                status_code=504,
            ) from exc

        except httpx.ConnectError as exc:
            raise WooCommerceAPIError(
                "API connection failed. Check your store URL "
                "and ensure WordPress is running.",
                status_code=503,
            ) from exc

        except httpx.InvalidURL as exc:
            raise WooCommerceAPIError(
                "Incorrect store URL. Check WC_STORE_URL "
                "in your .env file.",
                status_code=500,
            ) from exc

        except httpx.RequestError as exc:
            raise WooCommerceAPIError(
                f"Network request failed: {type(exc).__name__}.",
                status_code=502,
            ) from exc


    def request_custom(
        self,
        namespace: str,
        endpoint: str,
        params=None,
    ):
        """
        Send an authenticated GET request to a custom WordPress
        REST namespace using existing WooCommerce OAuth credentials.
        """

        if not namespace.startswith("wc-"):
            raise ValueError(
                "Custom namespace must start with 'wc-'."
            )

        url = (
            f"{WC_STORE_URL}/wp-json/"
            f"{namespace.strip('/')}/"
            f"{endpoint.lstrip('/')}"
        )

        request_url = str(
            httpx.URL(url).copy_merge_params(params or {})
        )

        try:
            signed_url, headers, _ = self.auth_client.sign(
                request_url,
                http_method="GET",
                body=None,
                headers={},
            )

            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(
                    signed_url,
                    headers=headers,
                )

            if response.is_error:
                self.handle_http_error(response)

            try:
                result = response.json()
            except ValueError as exc:
                raise WooCommerceAPIError(
                    "Custom API returned invalid JSON."
                ) from exc

            if not isinstance(result, (list, dict)):
                raise WooCommerceAPIError(
                    "Invalid custom API response."
                )

            return result

        except httpx.TimeoutException as exc:
            raise WooCommerceAPIError(
                f"Network timeout after {self.timeout} seconds.",
                status_code=504,
            ) from exc

        except httpx.ConnectError as exc:
            raise WooCommerceAPIError(
                "Could not connect to WordPress.",
                status_code=503,
            ) from exc

        except httpx.RequestError as exc:
            raise WooCommerceAPIError(
                f"Custom API request failed: {type(exc).__name__}.",
                status_code=502,
            ) from exc



    @staticmethod
    def handle_http_error(response):
        """Convert HTTP errors into readable WooCommerce errors."""

        status_code = response.status_code

        error_messages = {
            400: "Bad request. Check the request parameters.",
            401: "Authentication failed. Check your API credentials.",
            403: "Access denied. Check your API key permissions.",
            404: "API endpoint or resource not found.",
            405: "HTTP method not allowed.",
            408: "Request timeout.",
            409: "Conflict. The requested operation conflicts with existing data.",
            429: "Too many API requests. Try again later.",
            500: "Internal server error on the WordPress server.",
            502: "Bad gateway. The server is unavailable.",
            503: "WooCommerce service is unavailable.",
            504: "Gateway timeout. The server took too long to respond.",
        }

        message = error_messages.get(
            status_code,
            f"WooCommerce returned HTTP {status_code}."
        )

        try:
            error_data = response.json()

            if isinstance(error_data, dict):
                api_message = error_data.get("message")

                if api_message:
                    message += f"\nAPI details: {api_message}"

        except ValueError:
            pass

        raise WooCommerceAPIError(
            message,
            status_code=status_code
        )


def create_order(
    client: WooCommerceClient,
    product_id: int,
    quantity: int,
    status: str,
) -> dict:
    """Create a WooCommerce order."""

    allowed_statuses = {
        "processing",
        "completed",
        "pending",
        "on-hold",
    }

    if status not in allowed_statuses:
        raise ValueError(f"Invalid order status: {status}")

    if product_id <= 0 or quantity <= 0:
        raise ValueError("Product ID and quantity must be positive.")

    order_data = {
        "status": status,
        "currency": "INR",
        "payment_method": "cod",
        "payment_method_title": "Cash on delivery",
        "set_paid": False,
        "billing": {
            "first_name": "Test",
            "last_name": "Customer",
            "email": "test@example.com",
        },
        "line_items": [
            {
                "product_id": product_id,
                "quantity": quantity,
            }
        ],
    }

    response = client.request(
        method="POST",
        endpoint="orders",
        data=order_data,
    )

    if not isinstance(response, dict) or "id" not in response:
        raise WooCommerceAPIError(
            "Invalid response while creating WooCommerce order."
        )

    return response


def create_test_orders(client: WooCommerceClient) -> list:
    """Create five test orders with different statuses."""

    statuses = [
        "processing",
        "completed",
        "pending",
        "on-hold",
        "processing",
    ]

    created_orders = []

    for status in statuses:
        order = create_order(
            client=client,
            product_id=387,
            quantity=1,
            status=status,
        )

        created_orders.append(order)

        print("\nOrder created successfully!")
        print(f"Order ID       : {order.get('id')}")
        print(f"Order Number   : {order.get('number')}")
        print("Customer       : Test Customer")
        print("Email          : test@example.com")
        print(f"Status         : {order.get('status')}")
        print(f"Currency       : {order.get('currency')}")
        print(f"Total          : {order.get('total')}")
        print(
            f"Payment Method : "
            f"{order.get('payment_method_title')}"
        )

    print(f"\nTotal orders created: {len(created_orders)}")

    return created_orders

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("WOOCOMMERCE API ERROR HANDLING TESTS")
    print("=" * 60)

    class MockResponse:
        def __init__(self, status_code, message):
            self.status_code = status_code
            self._message = message

        def json(self):
            return {"message": self._message}

    test_cases = [
        (400, "Invalid request data"),
        (401, "Invalid API credentials"),
        (403, "Insufficient permissions"),
        (404, "Resource not found"),
        (405, "Method not allowed"),
        (408, "Request timeout"),
        (409, "Duplicate fulfillment"),
        (429, "Rate limit exceeded"),
        (500, "Internal server error"),
        (502, "Bad gateway"),
        (503, "Service unavailable"),
        (504, "Gateway timeout"),
    ]

    passed = 0
    failed = 0

    for status_code, api_message in test_cases:
        response = MockResponse(status_code, api_message)

        try:
            WooCommerceClient.handle_http_error(response)

            print(f"FAILED: HTTP {status_code} did not raise an exception.")
            failed += 1

        except WooCommerceAPIError as error:
            if (
                error.status_code == status_code
                and api_message in str(error)
            ):
                print(f"PASSED: HTTP {status_code} - {error.status_code}")
                passed += 1
            else:
                print(f"FAILED: HTTP {status_code} returned incorrect details.")
                failed += 1

    print("\n" + "=" * 60)
    print("ERROR HANDLING TEST SUMMARY")
    print("=" * 60)
    print("Total tests:", len(test_cases))
    print("Passed:", passed)
    print("Failed:", failed)

    assert failed == 0, "Some API error tests failed."

    print("\nAll API error handling tests passed.")
    print("No live WooCommerce API requests were sent.")


    from unittest.mock import patch

    print("\n" + "=" * 60)
    print("NETWORK AND API RESPONSE ERROR TESTS")
    print("=" * 60)

    class MockHTTPXClient:
        """Simulate HTTPX client behavior without network access."""

        def __init__(self, exception=None, response=None):
            self.exception = exception
            self.response = response

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def request(self, **kwargs):
            if self.exception:
                raise self.exception

            return self.response

    class MockHTTPResponse:
        def __init__(self, result=None, invalid_json=False):
            self.status_code = 200
            self.is_error = False
            self.headers = {}
            self.result = result
            self.invalid_json = invalid_json

        def json(self):
            if self.invalid_json:
                raise ValueError("Invalid JSON")

            return self.result

    client = WooCommerceClient()

    network_tests = [
        (
            "Connection timeout",
            httpx.TimeoutException("Simulated timeout"),
            504
        ),
        (
            "Connection failure",
            httpx.ConnectError("Simulated connection failure"),
            503
        ),
        (
            "Unexpected network error",
            httpx.NetworkError("Simulated network error"),
            502
        )
    ]

    passed = 0
    failed = 0

    for test_name, simulated_error, expected_status in network_tests:

        mock_client = MockHTTPXClient(exception=simulated_error)

        try:
            with patch(
                "httpx.Client",
                return_value=mock_client
            ):
                client.request("GET", "products")

            print("FAILED:", test_name)

            failed += 1

        except WooCommerceAPIError as error:

            if error.status_code == expected_status:
                print(
                    f"PASSED: {test_name} - "
                    f"Status {error.status_code}"
                )
                passed += 1
            else:
                print(
                    f"FAILED: {test_name} - "
                    f"Expected {expected_status}, "
                    f"received {error.status_code}"
                )
                failed += 1

    print("\nTesting invalid JSON response:")

    invalid_json_response = MockHTTPResponse(
        invalid_json=True
    )

    mock_client = MockHTTPXClient(
        response=invalid_json_response
    )

    try:
        with patch(
            "httpx.Client",
            return_value=mock_client
        ):
            client.request("GET", "products")

        print("FAILED: Invalid JSON was accepted.")
        failed += 1

    except WooCommerceAPIError as error:
        print("PASSED:", error)
        passed += 1

    print("\nTesting unexpected JSON structure:")

    unexpected_response = MockHTTPResponse(
        result="Unexpected text response"
    )

    mock_client = MockHTTPXClient(
        response=unexpected_response
    )

    try:
        with patch(
            "httpx.Client",
            return_value=mock_client
        ):
            client.request("GET", "products")

        print("FAILED: Unexpected JSON structure was accepted.")
        failed += 1

    except WooCommerceAPIError as error:
        print("PASSED:", error)
        passed += 1

    print("\n" + "=" * 60)
    print("NETWORK ERROR TEST SUMMARY")
    print("=" * 60)
    print("Total tests:", len(network_tests) + 2)
    print("Passed:", passed)
    print("Failed:", failed)

    assert failed == 0, "Some network error tests failed."

    print("\nAll network error tests passed.")
    print("Live WooCommerce API requests: 0")
    # --------------------------------------------------
    # FINAL INTEGRATION TEST: API ERROR PROPAGATION
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT API ERROR PROPAGATION TEST")
    print("=" * 60)

    from unittest.mock import Mock
    from api_client import WooCommerceAPIError

    manager = FulfillmentManager()

    manager.client.request = Mock(
        side_effect=WooCommerceAPIError(
            "Fulfillment not found.",
            status_code=404
        )
    )

    try:
        manager.retrieve_fulfillment(481, 9001)
        print("FAILED: Expected API error was not raised.")

    except WooCommerceAPIError as error:
        assert error.status_code == 404
        print("PASSED: API error propagated correctly.")
        print("Status Code:", error.status_code)
        print("Message:", error)

    print("Mocked API requests only. No live API request sent.")

    # --------------------------------------------------
    # INVALID INPUT PROTECTION TEST
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FULFILLMENT INVALID INPUT PROTECTION TEST")
    print("=" * 60)

    from unittest.mock import Mock

    manager = FulfillmentManager()
    manager.client.request = Mock()

    invalid_cases = [
        (0, 9001, "Invalid order ID"),
        (-1, 9001, "Negative order ID"),
        (481, 0, "Invalid fulfillment ID"),
        (481, -1, "Negative fulfillment ID"),
        (True, 9001, "Boolean order ID"),
        (481, True, "Boolean fulfillment ID"),
    ]

    passed = 0

    for order_id, fulfillment_id, description in invalid_cases:
        try:
            manager.retrieve_fulfillment(order_id, fulfillment_id)
            print("FAILED:", description)

        except ValueError:
            print("PASSED:", description)
            passed += 1

    assert passed == len(invalid_cases)
    assert manager.client.request.call_count == 0

    print("\nTotal tests:", len(invalid_cases))
    print("Passed:", passed)
    print("API requests sent:", manager.client.request.call_count)
    print("Invalid input protection test: PASSED")
