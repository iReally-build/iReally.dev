from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_health_reports_ok_and_db():
    # ASGITransport calls the app in-process: no server needed, but the
    # query still goes to the real Postgres from DATABASE_URL.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": True}
