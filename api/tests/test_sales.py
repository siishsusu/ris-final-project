from contextlib import contextmanager
from unittest.mock import MagicMock
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture
def server(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(app) as client:
        pool = MagicMock()
        app.state.pool = pool
        yield client, pool


def test_sale_replay_and_shortage(server):
    client, pool = server
    conn = pool.connection.return_value.__enter__.return_value

    class InsufficientStock(psycopg.Error):
        sqlstate = "BF002"

    cursor = MagicMock()
    cursor.fetchone.return_value = (71,)
    conn.execute.side_effect = [cursor, cursor, InsufficientStock()]
    key = uuid4()
    sale = {"store_id": 20, "book_id": 101, "qty": 1}
    for _ in range(2):
        response = client.post("/sales", json=sale, headers={"Idempotency-Key": str(key)})
        assert response.status_code == 201
        assert response.json() == {"sale_id": 71}
        assert conn.execute.call_args.args[1] == (key, 20, 101, 1)

    response = client.post("/sales", json={**sale, "qty": 2}, headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 409
    assert response.json() == {"error": {"code": "insufficient_stock"}}
    assert pool.connection.return_value.__exit__.call_args.args[0] is InsufficientStock


@pytest.mark.parametrize("state,status,code", [
    ("BF001", 404, "not_found"),
    ("BF003", 409, "idempotency_conflict"),
    ("BF004", 422, "invalid_request"),
])
def test_database_errors(server, state, status, code):
    client, pool = server

    class SaleError(psycopg.Error):
        sqlstate = state

    pool.connection.return_value.__enter__.return_value.execute.side_effect = SaleError()
    response = client.post("/sales", json={"store_id": 20, "book_id": 101, "qty": 1},
                           headers={"Idempotency-Key": str(uuid4())})
    assert (response.status_code, response.json()) == (status, {"error": {"code": code}})


@pytest.mark.parametrize("qty,key", [(0, str(uuid4())), (True, str(uuid4())), (1, None), (1, "bad-key")])
def test_invalid_sale_before_database(server, qty, key):
    client, pool = server
    response = client.post("/sales", json={"store_id": 20, "book_id": 101, "qty": qty},
                           headers={"Idempotency-Key": key} if key else {})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}
    pool.connection.assert_not_called()


def test_commit_failure(server):
    client, pool = server

    @contextmanager
    def failed_commit():
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = (71,)
        yield conn
        raise psycopg.OperationalError("connection lost during commit")

    pool.connection.side_effect = failed_commit
    response = client.post("/sales", json={"store_id": 20, "book_id": 101, "qty": 1},
                           headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 503


def test_health(server):
    client, pool = server
    assert client.get("/health").json() == {"status": "ok"}
    pool.connection.return_value.__enter__.return_value.execute.assert_called_once_with("SELECT 1")
    app.state.pool = None
    assert client.get("/health").status_code == 503
