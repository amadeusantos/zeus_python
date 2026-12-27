import pytest

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize("path", ["/users", "/roles"])
async def test_documents_the_list_items_as_result(client, path):
    document = (await client.get("/openapi.json")).json()

    response = document["paths"][path]["get"]["responses"]["200"]
    reference = response["content"]["application/json"]["schema"]["$ref"]
    properties = document["components"]["schemas"][reference.rsplit("/", 1)[-1]]["properties"]

    assert "result" in properties
    assert "results" not in properties
