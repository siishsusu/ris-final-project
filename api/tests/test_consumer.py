import json
from unittest.mock import MagicMock, call
from uuid import UUID

import pika
import psycopg
import pytest

from api.events.consumer import handle_delivery


EVENT_ID = UUID("e4bdbbe8-0634-4062-8261-7e6b6cd2b973")
EVENT = {
    "event_id": str(EVENT_ID),
    "shipment_id": 45,
    "event_type": "shipment.received",
    "occurred_at": "2026-01-15T12:00:00+00:00",
}


def deliver(conn, channel, body, tag=1):
    handle_delivery(conn, channel, pika.spec.Basic.Deliver(delivery_tag=tag), None, body)


def test_redelivery_uses_event_id_and_acks_after_commit():
    conn = MagicMock()
    channel = MagicMock()
    transaction = conn.transaction.return_value
    body = json.dumps(EVENT).encode()

    def ack_after_transaction(**_):
        transaction.__exit__.assert_called_once_with(None, None, None)

    channel.basic_ack.side_effect = ack_after_transaction
    for tag in (1, 2):
        transaction.__exit__.reset_mock()
        deliver(conn, channel, body, tag=tag)
        query, params = conn.execute.call_args.args
        assert "ON CONFLICT (event_id) DO NOTHING" in query
        assert params == (EVENT_ID, 45)

    assert channel.basic_ack.call_args_list == [call(delivery_tag=1), call(delivery_tag=2)]


@pytest.mark.parametrize("body", [
    b"broken json",
    json.dumps({**EVENT, "event_type": "shipment.dispatched"}).encode(),
    json.dumps({**EVENT, "shipment_id": True}).encode(),
    json.dumps({**EVENT, "occurred_at": "2026-01-15T12:00:00"}).encode(),
])
def test_invalid_event_is_rejected(body):
    conn = MagicMock()
    channel = MagicMock()

    deliver(conn, channel, body)

    conn.transaction.assert_not_called()
    channel.basic_ack.assert_not_called()
    channel.basic_reject.assert_called_once_with(delivery_tag=1, requeue=False)


@pytest.mark.parametrize("during_commit", [False, True])
def test_database_failure_leaves_message_unacknowledged(during_commit):
    conn = MagicMock()
    channel = MagicMock()
    failing_call = conn.transaction.return_value.__exit__ if during_commit else conn.execute
    failing_call.side_effect = psycopg.OperationalError("connection lost")

    with pytest.raises(psycopg.OperationalError):
        deliver(conn, channel, json.dumps(EVENT).encode())

    channel.basic_ack.assert_not_called()
    channel.basic_reject.assert_not_called()
