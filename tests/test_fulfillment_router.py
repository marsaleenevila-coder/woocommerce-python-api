import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.fulfillment_manager_service import (
    get_fulfillment_manager,
)


class MockFulfillmentManager:
    def __init__(self):
        self.calls = []

    def list_fulfillments(self, order_id):
        self.calls.append(("list", order_id))
        return [{"id": 10, "status": "unfulfilled"}]

    def retrieve_fulfillment(self, order_id, fulfillment_id):
        self.calls.append(("retrieve", order_id, fulfillment_id))
        return {"id": fulfillment_id, "status": "unfulfilled"}

    def create_fulfillment(self, order_id, data, confirm=False):
        self.calls.append(("create", order_id, data, confirm))
        return {"success": confirm, "id": 20}

    def update_fulfillment(
        self, order_id, fulfillment_id, data, confirm=False
    ):
        self.calls.append(
            ("update", order_id, fulfillment_id, data, confirm)
        )
        return {"success": confirm, "id": fulfillment_id}

    def delete_fulfillment(
        self, order_id, fulfillment_id, confirm=False
    ):
        self.calls.append(
            ("delete", order_id, fulfillment_id, confirm)
        )
        return {"success": confirm}

    def get_fulfillment_metadata(self, order_id, fulfillment_id):
        self.calls.append(("get_metadata", order_id, fulfillment_id))
        return [{"key": "_items", "value": [{"item_id": 1, "qty": 1}]}]

    def update_fulfillment_metadata(
        self, order_id, fulfillment_id, key, value, confirm=False
    ):
        self.calls.append(
            ("update_metadata", order_id, fulfillment_id, key, value, confirm)
        )
        return {"success": confirm}

    def delete_fulfillment_metadata(
        self, order_id, fulfillment_id, key, confirm=False
    ):
        self.calls.append(
            ("delete_metadata", order_id, fulfillment_id, key, confirm)
        )
        return {"success": confirm}

    def lookup_tracking_number(self, order_id, tracking_number):
        self.calls.append(("lookup_tracking", order_id, tracking_number))
        return {"tracking_number": tracking_number}

    def get_tracking_details(self, order_id, fulfillment_id):
        self.calls.append(("tracking_details", order_id, fulfillment_id))
        return {"tracking_number": "TEST123"}

    def prepare_fulfillment_import(self, records):
        self.calls.append(("prepare_import", records))
        return {"success": True, "prepared_count": len(records)}

    def import_fulfillments(self, records, confirm=False):
        self.calls.append(("import", records, confirm))
        return {"success": confirm, "imported_count": len(records) if confirm else 0}


@pytest.fixture
def manager():
    return MockFulfillmentManager()


@pytest.fixture
def client(manager):
    app.dependency_overrides[get_fulfillment_manager] = lambda: manager

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_list_fulfillments(client, manager):
    response = client.get("/api/v1/orders/5/fulfillments")

    assert response.status_code == 200
    assert response.json()[0]["id"] == 10
    assert manager.calls[0] == ("list", 5)


def test_retrieve_fulfillment(client, manager):
    response = client.get("/api/v1/orders/5/fulfillments/10")

    assert response.status_code == 200
    assert response.json()["id"] == 10


def test_create_fulfillment_without_confirmation(client, manager):
    response = client.post(
        "/api/v1/orders/5/fulfillments",
        json={
            "status": "unfulfilled",
            "is_fulfilled": False,
            "meta_data": [
                {
                    "key": "_items",
                    "value": [{"item_id": 1, "qty": 1}],
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is False
    assert manager.calls[0][3] is False


def test_create_fulfillment_with_confirmation(client, manager):
    response = client.post(
        "/api/v1/orders/5/fulfillments?confirm=true",
        json={
            "status": "unfulfilled",
            "is_fulfilled": False,
            "meta_data": [
                {
                    "key": "_items",
                    "value": [{"item_id": 1, "qty": 1}],
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert manager.calls[0][3] is True


def test_update_fulfillment(client, manager):
    response = client.put(
        "/api/v1/orders/5/fulfillments/10?confirm=true",
        json={
            "status": "fulfilled",
            "is_fulfilled": True,
            "meta_data": [
                {
                    "key": "_items",
                    "value": [{"item_id": 1, "qty": 1}],
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_delete_fulfillment(client, manager):
    response = client.delete(
        "/api/v1/orders/5/fulfillments/10?confirm=true"
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_get_fulfillment_metadata(client):
    response = client.get(
        "/api/v1/orders/5/fulfillments/10/metadata"
    )

    assert response.status_code == 200
    assert response.json()[0]["key"] == "_items"


def test_update_fulfillment_metadata(client):
    response = client.put(
        "/api/v1/orders/5/fulfillments/10/metadata",
        json={
            "metadata_key": "_tracking_number",
            "metadata_value": "TEST123",
            "confirm": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_delete_fulfillment_metadata(client):
    response = client.delete(
        "/api/v1/orders/5/fulfillments/10/metadata"
        "?metadata_key=_tracking_number&confirm=true"
    )

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_tracking_lookup(client):
    response = client.post(
        "/api/v1/orders/5/fulfillments/lookup",
        json={"tracking_number": "TEST123"},
    )

    assert response.status_code == 200
    assert response.json()["tracking_number"] == "TEST123"


def test_get_tracking_details(client):
    response = client.get(
        "/api/v1/orders/5/fulfillments/10/tracking"
    )

    assert response.status_code == 200
    assert response.json()["tracking_number"] == "TEST123"


def test_prepare_fulfillment_import(client):
    response = client.post(
        "/api/v1/orders/fulfillments/import/prepare",
        json={
            "records": [
                {
                    "order_id": 5,
                    "fulfillment": {
                        "status": "unfulfilled",
                        "is_fulfilled": False,
                        "meta_data": [
                            {
                                "key": "_items",
                                "value": [{"item_id": 1, "qty": 1}],
                            }
                        ],
                    },
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["prepared_count"] == 1


def test_import_fulfillments_without_confirmation(client):
    response = client.post(
        "/api/v1/orders/fulfillments/import",
        json={
            "records": [
                {
                    "order_id": 5,
                    "fulfillment": {
                        "status": "unfulfilled",
                        "is_fulfilled": False,
                        "meta_data": [
                            {
                                "key": "_items",
                                "value": [{"item_id": 1, "qty": 1}],
                            }
                        ],
                    },
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is False
    assert response.json()["imported_count"] == 0


def test_import_fulfillments_with_confirmation(client):
    response = client.post(
        "/api/v1/orders/fulfillments/import",
        json={
            "confirm": True,
            "records": [
                {
                    "order_id": 5,
                    "fulfillment": {
                        "status": "unfulfilled",
                        "is_fulfilled": False,
                        "meta_data": [
                            {
                                "key": "_items",
                                "value": [{"item_id": 1, "qty": 1}],
                            }
                        ],
                    },
                }
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["imported_count"] == 1


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/orders/0/fulfillments",
        "/api/v1/orders/5/fulfillments/0",
    ],
)
def test_fulfillment_routes_reject_invalid_ids(client, path):
    response = client.get(path)

    assert response.status_code == 422


def test_tracking_lookup_rejects_empty_tracking_number(client):
    response = client.post(
        "/api/v1/orders/5/fulfillments/lookup",
        json={"tracking_number": ""},
    )

    assert response.status_code == 422
