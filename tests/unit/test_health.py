from fastapi import FastAPI

from api.user import user_router


def test_liveness_probe(client):
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_users_get_endpoints_bind_query_parameters():
    app = FastAPI()
    app.include_router(user_router, prefix="/users")
    schema = app.openapi()

    users_get = schema["paths"]["/users"]["get"]
    choices_get = schema["paths"]["/users/choices"]["get"]

    assert "requestBody" not in users_get
    assert "requestBody" not in choices_get
    assert {p["name"] for p in users_get["parameters"] if p["in"] == "query"} >= {
        "page",
        "page_size",
        "name",
        "mobile",
        "role_ids",
        "status",
    }
    assert {p["name"] for p in choices_get["parameters"] if p["in"] == "query"} == {"name"}
