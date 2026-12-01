import json
import logging
import os
from time import sleep

import pika
import psycopg
from pika.adapters.blocking_connection import BlockingChannel


LOGGER = logging.getLogger(__name__)
SHIPMENT_QUEUE = "shipment.received"
POLL_INTERVAL = 0.5
RETRY_DELAY = 2


def publish_next(conn: psycopg.Connection, channel: BlockingChannel) -> bool:
    with conn.transaction():
        event = conn.execute(
            """
            SELECT event_id, shipment_id, event_type, occurred_at
            FROM shipment_outbox
            WHERE published_at IS NULL AND event_type = %s
            ORDER BY occurred_at, event_id
            LIMIT 1 FOR UPDATE SKIP LOCKED
            """,
            (SHIPMENT_QUEUE,),
        ).fetchone()
        if event is None:
            return False

        event_id, shipment_id, event_type, occurred_at = event
        body = json.dumps({
            "event_id": str(event_id),
            "shipment_id": shipment_id,
            "event_type": event_type,
            "occurred_at": occurred_at.isoformat(),
        }).encode("utf-8")

        # In confirm mode, an unroutable or rejected publish raises an exception.
        # Let it leave the transaction so the outbox row stays available for retry.
        channel.basic_publish(
            exchange="",
            routing_key=SHIPMENT_QUEUE,
            body=body,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                message_id=str(event_id),
                type=event_type,
            ),
            mandatory=True,
        )
        conn.execute(
            "UPDATE shipment_outbox SET published_at = clock_timestamp() WHERE event_id = %s",
            (event_id,),
        )
    return True


def run(database_url: str, rabbitmq_url: str):
    parameters = pika.URLParameters(rabbitmq_url)
    parameters.socket_timeout = 5
    parameters.stack_timeout = 10
    parameters.blocked_connection_timeout = 10
    parameters.heartbeat = 30
    while True:
        try:
            with pika.BlockingConnection(parameters) as broker:
                channel = broker.channel()
                channel.queue_declare(queue=SHIPMENT_QUEUE, durable=True)
                channel.confirm_delivery()
                with psycopg.connect(database_url, connect_timeout=5, autocommit=True) as conn:
                    while True:
                        if not publish_next(conn, channel):
                            broker.sleep(POLL_INTERVAL)
        except (pika.exceptions.AMQPError, psycopg.OperationalError) as exc:
            LOGGER.warning("Shipment publisher will reconnect after %s", type(exc).__name__)
            sleep(RETRY_DELAY)


def main():
    logging.basicConfig(level=logging.INFO)
    try:
        database_url = os.environ["DATABASE_URL"]
        rabbitmq_url = os.environ["RABBITMQ_URL"]
    except KeyError as exc:
        raise SystemExit(f"Set {exc.args[0]} to start the shipment publisher.") from None
    try:
        run(database_url, rabbitmq_url)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
