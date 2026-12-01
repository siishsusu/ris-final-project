-- ============================================================
-- Application role permissions
-- ============================================================

GRANT USAGE ON SCHEMA public TO bookflow;

-- Business tables.
GRANT SELECT, INSERT, UPDATE ON TABLE
    books,
    locations,
    inventory,
    sales,
    suppliers,
    shipments,
    shipment_items,
    demand_events,
    shipment_outbox,
    shipment_event_log
TO bookflow;

-- Migration metadata.
GRANT SELECT, INSERT, UPDATE ON TABLE schema_migrations
TO bookflow;

-- Read-only stock view.
GRANT SELECT ON TABLE book_stock_totals
TO bookflow;

-- Identity sequences used by BookFlow.
GRANT USAGE, SELECT ON SEQUENCE
    books_id_seq,
    locations_id_seq,
    sales_id_seq,
    suppliers_id_seq,
    shipments_id_seq,
    demand_events_id_seq
TO bookflow;

-- Business functions.
GRANT EXECUTE ON FUNCTION
    create_sale(uuid, bigint, bigint, integer)
TO bookflow;

GRANT EXECUTE ON FUNCTION
    availability(bigint)
TO bookflow;

GRANT EXECUTE ON FUNCTION
    create_shipment(uuid, text, bigint, bigint, bigint, jsonb)
TO bookflow;

GRANT EXECUTE ON FUNCTION
    dispatch_shipment(uuid, bigint)
TO bookflow;

GRANT EXECUTE ON FUNCTION
    receive_shipment(uuid, bigint)
TO bookflow;

GRANT EXECUTE ON FUNCTION
    shortages(timestamptz)
TO bookflow;
