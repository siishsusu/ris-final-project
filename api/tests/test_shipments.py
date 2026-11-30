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
