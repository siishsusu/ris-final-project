from uuid import uuid4

import psycopg
import pytest


ITEMS = [{"book_id": 101, "qty": 3}, {"book_id": 102, "qty": 1}]
TRANSFER = {"kind": "transfer", "from_location_id": 10, "to_location_id": 20, "items": ITEMS}
INBOUND = {"kind": "inbound", "supplier_id": 30, "to_location_id": 10, "items": ITEMS}


@pytest.mark.parametrize("body", [TRANSFER, INBOUND])
def test_create_and_replay(server, body):
    client, pool = server
    execute = pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchone.return_value = (45, "created")
    key = uuid4()
    for items in (ITEMS, ITEMS[::-1]):
        response = client.post("/shipments", json={**body, "items": items},
                               headers={"Idempotency-Key": str(key)})
        assert response.status_code == 201
        assert response.json() == {"shipment_id": 45, "status": "created"}
        args = execute.call_args.args[1]
        assert args[:-1] == (key, body["kind"], body.get("supplier_id"),
                             body.get("from_location_id"), body["to_location_id"])
        assert args[-1].obj == ITEMS


@pytest.mark.parametrize("changes", [
    {"items": []}, {"items": [ITEMS[0], ITEMS[0]]},
    {"items": [{"book_id": 101, "qty": 0}]}, {"supplier_id": 30},
    {"from_location_id": None}, {"kind": "inbound"}, {"kind": "unknown"},
])
def test_invalid_shipment(server, changes):
    client, pool = server
    response = client.post("/shipments", json={**TRANSFER, **changes},
                           headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}
    pool.connection.assert_not_called()


@pytest.mark.parametrize("state,status,code", [
    ("BF003", 409, "idempotency_conflict"),
    ("BF001", 404, "not_found"),
    ("BF004", 422, "invalid_request"),
])
def test_create_shipment_error(server, state, status, code):
    client, pool = server

    class ShipmentError(psycopg.Error):
        sqlstate = state

    pool.connection.return_value.__enter__.return_value.execute.side_effect = ShipmentError()
    response = client.post("/shipments", json=TRANSFER, headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == status
    assert response.json() == {"error": {"code": code}}


def test_dispatch_and_replay(server):
    client, pool = server
    execute = pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchone.return_value = (45, "in_transit")
    key = uuid4()
    for _ in range(2):
        response = client.post("/shipments/45/dispatch", headers={"Idempotency-Key": str(key)})
        assert response.status_code == 200
        assert response.json() == {"shipment_id": 45, "status": "in_transit"}
        assert execute.call_args.args[1] == (key, 45)


@pytest.mark.parametrize("state,status,code", [
    ("BF001", 404, "not_found"),
    ("BF002", 409, "insufficient_stock"),
    ("BF003", 409, "idempotency_conflict"),
    ("BF005", 409, "invalid_transition"),
])
def test_dispatch_failure_rolls_back(server, state, status, code):
    client, pool = server

    class DispatchError(psycopg.Error):
        sqlstate = state

    connection = pool.connection.return_value
    connection.__enter__.return_value.execute.side_effect = DispatchError()
    response = client.post("/shipments/45/dispatch", headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == status
    assert response.json() == {"error": {"code": code}}
    assert connection.__exit__.call_args.args[0] is DispatchError


@pytest.mark.parametrize("shipment_id,key", [("0", str(uuid4())), ("45", None), ("45", "invalid")])
def test_dispatch_invalid_request(server, shipment_id, key):
    client, pool = server
    response = client.post(f"/shipments/{shipment_id}/dispatch",
                           headers={"Idempotency-Key": key} if key else {})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}
    pool.connection.assert_not_called()


def test_receive_and_replay(server):
    client, pool = server
    execute = pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchone.return_value = (45, "delivered")
    key = uuid4()
    for _ in range(2):
        response = client.post("/shipments/45/receive", headers={"Idempotency-Key": str(key)})
        assert response.status_code == 200
        assert response.json() == {"shipment_id": 45, "status": "delivered"}
        query, params = execute.call_args.args
        assert "FROM receive_shipment(" in query
        assert params == (key, 45)


@pytest.mark.parametrize("state,status,code", [
    ("BF001", 404, "not_found"),
    ("BF003", 409, "idempotency_conflict"),
    ("BF005", 409, "invalid_transition"),
])
def test_receive_failure(server, state, status, code):
    client, pool = server

    class ReceiptError(psycopg.Error):
        sqlstate = state

    connection = pool.connection.return_value
    connection.__enter__.return_value.execute.side_effect = ReceiptError()
    response = client.post("/shipments/45/receive", headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == status
    assert response.json() == {"error": {"code": code}}
    assert connection.__exit__.call_args.args[0] is ReceiptError


def test_receive_commit_failure(server):
    client, pool = server
    connection = pool.connection.return_value
    connection.__enter__.return_value.execute.return_value.fetchone.return_value = (45, "delivered")
    connection.__exit__.side_effect = psycopg.OperationalError()
    response = client.post("/shipments/45/receive", headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 503
    assert response.json() == {"error": {"code": "database_unavailable"}}
