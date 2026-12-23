import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_settings
from app.main import create_app
from app.services.evaluation_runs import EvaluationRunService
from tests.integration.conftest import needs_db

pytestmark = [pytest.mark.integration, needs_db]


def make_client(db: async_sessionmaker[AsyncSession]) -> httpx.AsyncClient:
    app = create_app()
    app.state.evaluation_runs = EvaluationRunService(db, get_settings())
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


async def test_run_endpoint_saves_a_deterministic_run_and_rate_limits(
    db: async_sessionmaker[AsyncSession],
) -> None:
    async with make_client(db) as client:
        response = await client.post("/api/v1/evaluations/run")
        assert response.status_code == 200
        run = response.json()
        assert run["mode"] == "deterministic" and run["status"] == "completed"
        assert run["total_cases"] >= 20 and len(run["results"]) == run["total_cases"]
        assert run["passed_cases"] == sum(r["passed"] for r in run["results"])
        assert run["tool_selection_accuracy"] == pytest.approx(
            run["passed_cases"] / run["total_cases"], abs=1e-4
        )
        listed = (await client.get("/api/v1/evaluations")).json()
        assert listed[0]["id"] == run["id"] and listed[0]["mode"] == "deterministic"

        again = await client.post("/api/v1/evaluations/run")  # inside the cooldown
        assert again.status_code == 409
        assert again.json()["error"]["code"] == "EVALUATION_BUSY"
        assert len((await client.get("/api/v1/evaluations")).json()) == 1
