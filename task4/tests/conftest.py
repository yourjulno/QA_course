import pytest

from clients.api_client import ApiClient
from data.orders import valid_order


@pytest.fixture
def api():
    client = ApiClient()
    yield client
    client.close()


@pytest.fixture
def create_order(api):
    def create(payload=None):
        response = api.create_order(valid_order() if payload is None else payload)
        assert response.status_code == 201, response.text
        return response
    return create
