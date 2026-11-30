from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator


EntityId = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=2**31 - 1)]


class SaleRequest(BaseModel):
    store_id: EntityId
    book_id: EntityId
    qty: Quantity


class ShipmentItem(BaseModel):
    book_id: EntityId
    qty: Quantity


class Shipment(BaseModel):
    to_location_id: EntityId
    items: Annotated[list[ShipmentItem], Field(min_length=1)]

    @field_validator("items")
    @classmethod
    def canonical_items(cls, items: list[ShipmentItem]) -> list[ShipmentItem]:
        if len({item.book_id for item in items}) != len(items):
            raise ValueError("duplicate book in shipment")
        return sorted(items, key=lambda item: item.book_id)


class InboundShipment(Shipment):
    kind: Literal["inbound"]
    supplier_id: EntityId
    from_location_id: None = None


class TransferShipment(Shipment):
    kind: Literal["transfer"]
    from_location_id: EntityId
    supplier_id: None = None


class CreatedShipment(BaseModel):
    shipment_id: EntityId
    status: Literal["created"]


class DispatchedShipment(BaseModel):
    shipment_id: EntityId
    status: Literal["in_transit"]


class ReceivedShipment(BaseModel):
    shipment_id: EntityId
    status: Literal["delivered"]


class LocationStock(BaseModel):
    location_id: int
    qty: int


class SaleReceipt(BaseModel):
    sale_id: int


class Shortage(BaseModel):
    store_id: EntityId
    book_id: EntityId
    demand_qty: int
    available_qty: int
    shortage_qty: int
