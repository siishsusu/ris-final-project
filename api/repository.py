from datetime import datetime
from uuid import UUID

from psycopg.types.json import Jsonb

from .schemas import (
    CreatedShipment, DispatchedShipment, InboundShipment, LocationStock,
    ReceivedShipment, SaleReceipt, SaleRequest, Shortage, TransferShipment,
)


def health(conn):
    conn.execute("SELECT 1")


def create_sale(conn, key: UUID, sale: SaleRequest) -> SaleReceipt:
    row = conn.execute("SELECT create_sale(%s::uuid, %s::bigint, %s::bigint, %s::integer)",
                 (key, sale.store_id, sale.book_id, sale.qty)).fetchone()
    return SaleReceipt(sale_id=row[0])


def availability(conn, book_id: int) -> list[LocationStock]:
    rows = conn.execute(
        "SELECT location_id, qty FROM availability(%s::bigint) ORDER BY location_id",
        (book_id,),
    ).fetchall()
    return [LocationStock(location_id=location, qty=qty) for location, qty in rows]


def create_shipment(conn, key: UUID, shipment: InboundShipment | TransferShipment) -> CreatedShipment:
    row = conn.execute(
        "SELECT shipment_id, status FROM create_shipment("
        "%s::uuid, %s::text, %s::bigint, %s::bigint, %s::bigint, %s::jsonb)",
        (key, shipment.kind, shipment.supplier_id, shipment.from_location_id,
         shipment.to_location_id, Jsonb([item.model_dump() for item in shipment.items])),
    ).fetchone()
    return CreatedShipment(shipment_id=row[0], status=row[1])


def dispatch_shipment(conn, key: UUID, shipment_id: int) -> DispatchedShipment:
    row = conn.execute("SELECT shipment_id, status FROM dispatch_shipment(%s::uuid, %s::bigint)",
                 (key, shipment_id)).fetchone()
    return DispatchedShipment(shipment_id=row[0], status=row[1])


def receive_shipment(conn, key: UUID, shipment_id: int) -> ReceivedShipment:
    row = conn.execute(
        "SELECT shipment_id, status FROM receive_shipment(%s::uuid, %s::bigint)",
        (key, shipment_id),
    ).fetchone()
    return ReceivedShipment(shipment_id=row[0], status=row[1])


def shortages(conn, as_of: datetime) -> list[Shortage]:
    rows = conn.execute(
        "SELECT store_id, book_id, demand_qty, available_qty, shortage_qty "
        "FROM shortages(%s::timestamptz) ORDER BY store_id, book_id",
        (as_of,),
    ).fetchall()
    return [Shortage(store_id=store, book_id=book, demand_qty=demand,
                     available_qty=available, shortage_qty=missing)
            for store, book, demand, available, missing in rows]
