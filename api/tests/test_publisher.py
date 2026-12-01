import json
from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pika
import pytest

from api.events.publisher import SHIPMENT_QUEUE, publish_next


def test_confirmed_event_is_marked_published():
    conn = MagicMock()
    channel = MagicMock()
    event_id = uuid4()
    occurred_at = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
    conn.execute.return_value.fetchone.return_value = (
        event_id, 45, SHIPMENT_QUEUE, occurred_at,
    )

    def confirm(**kwargs):
        assert conn.execute.call_count == 1
        conn.transaction.return_value.__exit__.assert_not_called()
        assert kwargs["exchange"] == ""
        assert kwargs["routing_key"] == SHIPMENT_QUEUE
        assert kwargs["mandatory"] is True
        assert kwargs["properties"].delivery_mode == 2
        assert kwargs["properties"].message_id == str(event_id)
        assert json.loads(kwargs["body"]) == {
            "event_id": str(event_id),
            "shipment_id": 45,
            "event_type": SHIPMENT_QUEUE,
            "occurred_at": occurred_at.isoformat(),
        }

    channel.basic_publish.side_effect = confirm

    assert publish_next(conn, channel) is True
    assert "FOR UPDATE SKIP LOCKED" in conn.execute.call_args_list[0].args[0]
    query, params = conn.execute.call_args.args
    assert "SET published_at" in query
    assert params == (event_id,)
    conn.transaction.return_value.__exit__.assert_called_once_with(None, None, None)


@pytest.mark.parametrize("failure", [pika.exceptions.NackError, pika.exceptions.UnroutableError])
def test_unconfirmed_event_remains_pending(failure):
    conn = MagicMock()
    channel = MagicMock()
    conn.execute.return_value.fetchone.return_value = (
        uuid4(), 45, SHIPMENT_QUEUE, datetime.now(timezone.utc),
    )
    channel.basic_publish.side_effect = failure([])

    with pytest.raises(failure):
        publish_next(conn, channel)

    assert conn.execute.call_count == 1
    assert conn.transaction.return_value.__exit__.call_args.args[0] is failure


def test_empty_outbox_does_not_publish():
    conn = MagicMock()
    channel = MagicMock()
    conn.execute.return_value.fetchone.return_value = None

    assert publish_next(conn, channel) is False
    channel.basic_publish.assert_not_called()
    assert conn.execute.call_count == 1
