import logging
import os
from functools import partial
from time import sleep
from typing import Literal
from uuid import UUID

import pika
import psycopg
from pika.adapters.blocking_connection import BlockingChannel
from pydantic import AwareDatetime, BaseModel, ValidationError

from ..schemas import EntityId
from .broker import RETRY_DELAY, SHIPMENT_QUEUE, connection_parameters


LOGGER = logging.getLogger(__name__)


class ShipmentReceived(BaseModel):
    event_id: UUID
    shipment_id: EntityId
    event_type: Literal["shipment.received"]
    occurred_at: AwareDatetime


def handle_delivery(
    conn: psycopg.Connection,
    channel: BlockingChannel,
    method: pika.spec.Basic.Deliver,
    _properties: pika.BasicProperties,
    body: bytes,
) -> None:
    try:
        event = ShipmentReceived.model_validate_json(body, strict=True)
    except ValidationError:
        LOGGER.warning("Rejecting invalid shipment receipt event")
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return

    with conn.transaction():
        conn.execute(
            """
            INSERT INTO shipment_event_log (event_id, shipment_id, processed_at)
            VALUES (%s, %s, clock_timestamp())
            ON CONFLICT (event_id) DO NOTHING
            """,
            (event.event_id, event.shipment_id),
        )
    channel.basic_ack(delivery_tag=method.delivery_tag)


def run(database_url: str, rabbitmq_url: str) -> None:
    parameters = connection_parameters(rabbitmq_url)
    while True:
        try:
            with pika.BlockingConnection(parameters) as broker:
                channel = broker.channel()
                channel.queue_declare(queue=SHIPMENT_QUEUE, durable=True)
                channel.basic_qos(prefetch_count=1)
                with psycopg.connect(database_url, connect_timeout=5, autocommit=True) as conn:
                    channel.basic_consume(
                        queue=SHIPMENT_QUEUE,
                        on_message_callback=partial(handle_delivery, conn),
                        auto_ack=False,
                    )
                    channel.start_consuming()
        except (pika.exceptions.AMQPError, psycopg.OperationalError) as exc:
            LOGGER.warning("Shipment consumer will reconnect after %s", type(exc).__name__)
            sleep(RETRY_DELAY)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        database_url = os.environ["DATABASE_URL"]
        rabbitmq_url = os.environ["RABBITMQ_URL"]
    except KeyError as exc:
        raise SystemExit(f"Set {exc.args[0]} to start the shipment consumer.") from None
    try:
        run(database_url, rabbitmq_url)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
