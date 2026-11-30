from datetime import datetime, timezone
from unittest.mock import MagicMock

import psycopg
import pytest

from api.main import app


def test_shortages_on_replica(server):
    client, primary = server
    app.state.report_pool = MagicMock()
    execute = app.state.report_pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchall.return_value = [(20, 101, 6, 0, 6)]
    response = client.get("/reports/shortages", params={"as_of": "2026-01-15T14:00:00+02:00"})
    assert response.status_code == 200
    assert response.json() == [
        {"store_id": 20, "book_id": 101, "demand_qty": 6, "available_qty": 0, "shortage_qty": 6}
    ]
    assert execute.call_args.args[1] == (datetime(2026, 1, 15, 12, tzinfo=timezone.utc),)
    primary.connection.assert_not_called()


def test_empty_report_defaults_to_now(server):
    client, _ = server
    app.state.report_pool = MagicMock()
    execute = app.state.report_pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchall.return_value = []
    before = datetime.now(timezone.utc)
    response = client.get("/reports/shortages")
    assert response.status_code == 200
    assert response.json() == []
    assert before <= execute.call_args.args[1][0] <= datetime.now(timezone.utc)


@pytest.mark.parametrize("value", ["2026-01-15T12:00:00", "2026-01-15", "1700000000", "bad"])
def test_invalid_report_time(server, value):
    client, _ = server
    response = client.get("/reports/shortages", params={"as_of": value})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}


@pytest.mark.parametrize("configured", [False, True])
def test_unavailable_replica(server, configured):
    client, primary = server
    if configured:
        app.state.report_pool = MagicMock()
        app.state.report_pool.connection.side_effect = psycopg.OperationalError()
    response = client.get("/reports/shortages")
    assert response.status_code == 503
    assert response.json() == {"error": {"code": "report_database_unavailable"}}
    primary.connection.assert_not_called()
    assert client.get("/health").status_code == 200
