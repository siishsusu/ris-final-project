-- ============================================================
-- TEST FIXTURE
-- ============================================================

INSERT INTO books (
    id, isbn, title, author, category, publication_year
)
VALUES (
    900001, 'TEST-900001', 'BookFlow Edge Test Book',
    'Test Author', 'Testing', 2026
);

INSERT INTO locations (id, code, name, kind, city)
VALUES
    (900001, 'EDGE-WH', 'Edge Test Warehouse', 'warehouse', 'Kyiv'),
    (900002, 'EDGE-ST', 'Edge Test Store', 'store', 'Kyiv');

INSERT INTO suppliers (id, name)
VALUES (900001, 'Edge Test Supplier');

INSERT INTO inventory (location_id, book_id, qty)
VALUES
    (900001, 900001, 2),
    (900002, 900001, 20);

-- ============================================================
-- EDGE CASE TESTS
-- ============================================================

DO $$
DECLARE
    v_shipment_a BIGINT;
    v_shipment_b BIGINT;
    v_shipment_insufficient BIGINT;
    v_inbound_a BIGINT;
    v_inbound_b BIGINT;

    v_status TEXT;
    v_error TEXT;
    v_qty INTEGER;
    v_count INTEGER;
    v_sale_id BIGINT;
BEGIN
    RAISE NOTICE 'EDGE TEST 1: Create shipment key conflict';

    SELECT shipment_id
    INTO v_shipment_a
    FROM create_shipment(
        '20000000-0000-0000-0000-000000000001'::UUID,
        'transfer', NULL, 900001, 900002,
        '[{"book_id":900001,"qty":1}]'::JSONB
    );

    v_error := NULL;

    BEGIN
        PERFORM *
        FROM create_shipment(
            '20000000-0000-0000-0000-000000000001'::UUID,
            'transfer', NULL, 900001, 900002,
            '[{"book_id":900001,"qty":2}]'::JSONB
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF003' THEN
        RAISE EXCEPTION 'Expected BF003, got %', v_error;
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM shipments
    WHERE idempotency_key =
        '20000000-0000-0000-0000-000000000001'::UUID;

    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Create key conflict created duplicate shipment';
    END IF;

    RAISE NOTICE 'PASS: create key conflict';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 2: Dispatch key conflict';

    SELECT shipment_id
    INTO v_shipment_b
    FROM create_shipment(
        '20000000-0000-0000-0000-000000000002'::UUID,
        'transfer', NULL, 900001, 900002,
        '[{"book_id":900001,"qty":1}]'::JSONB
    );

    SELECT status INTO v_status
    FROM dispatch_shipment(
        '30000000-0000-0000-0000-000000000001'::UUID,
        v_shipment_a
    );

    IF v_status <> 'in_transit' THEN
        RAISE EXCEPTION 'Expected in_transit after dispatch';
    END IF;

    v_error := NULL;

    BEGIN
        PERFORM *
        FROM dispatch_shipment(
            '30000000-0000-0000-0000-000000000001'::UUID,
            v_shipment_b
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF003' THEN
        RAISE EXCEPTION 'Expected BF003, got %', v_error;
    END IF;

    SELECT status INTO v_status
    FROM shipments WHERE id = v_shipment_b;

    IF v_status <> 'created' THEN
        RAISE EXCEPTION 'Shipment B state changed unexpectedly';
    END IF;

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900001 AND book_id = 900001;

    IF v_qty <> 1 THEN
        RAISE EXCEPTION 'Unexpected warehouse stock: %', v_qty;
    END IF;

    RAISE NOTICE 'PASS: dispatch key conflict';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 3: Insufficient transfer stock';

    SELECT shipment_id
    INTO v_shipment_insufficient
    FROM create_shipment(
        '20000000-0000-0000-0000-000000000003'::UUID,
        'transfer', NULL, 900001, 900002,
        '[{"book_id":900001,"qty":2}]'::JSONB
    );

    v_error := NULL;

    BEGIN
        PERFORM *
        FROM dispatch_shipment(
            '30000000-0000-0000-0000-000000000002'::UUID,
            v_shipment_insufficient
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF002' THEN
        RAISE EXCEPTION 'Expected BF002, got %', v_error;
    END IF;

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900001 AND book_id = 900001;

    IF v_qty <> 1 THEN
        RAISE EXCEPTION 'Warehouse stock changed after failed dispatch';
    END IF;

    SELECT status INTO v_status
    FROM shipments WHERE id = v_shipment_insufficient;

    IF v_status <> 'created' THEN
        RAISE EXCEPTION 'Shipment state changed after failed dispatch';
    END IF;

    RAISE NOTICE 'PASS: insufficient transfer stock';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 4: Inbound shipment lifecycle';

    -- Inbound shipments must be delivered to a warehouse.
    SELECT shipment_id INTO v_inbound_a
    FROM create_shipment(
        '20000000-0000-0000-0000-000000000004'::UUID,
        'inbound', 900001, NULL, 900001,
        '[{"book_id":900001,"qty":4}]'::JSONB
    );

    SELECT shipment_id INTO v_inbound_b
    FROM create_shipment(
        '20000000-0000-0000-0000-000000000005'::UUID,
        'inbound', 900001, NULL, 900001,
        '[{"book_id":900001,"qty":5}]'::JSONB
    );

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900001 AND book_id = 900001;

    IF v_qty <> 1 THEN
        RAISE EXCEPTION 'Inbound creation changed inventory';
    END IF;

    PERFORM *
    FROM dispatch_shipment(
        '30000000-0000-0000-0000-000000000003'::UUID,
        v_inbound_a
    );

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900001 AND book_id = 900001;

    IF v_qty <> 1 THEN
        RAISE EXCEPTION 'Inbound dispatch changed inventory';
    END IF;

    PERFORM *
    FROM dispatch_shipment(
        '30000000-0000-0000-0000-000000000004'::UUID,
        v_inbound_b
    );

    SELECT status INTO v_status
    FROM receive_shipment(
        '40000000-0000-0000-0000-000000000001'::UUID,
        v_inbound_a
    );

    IF v_status <> 'delivered' THEN
        RAISE EXCEPTION 'Expected delivered after inbound receive';
    END IF;

    v_error := NULL;

    BEGIN
        PERFORM *
        FROM receive_shipment(
            '40000000-0000-0000-0000-000000000001'::UUID,
            v_inbound_b
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF003' THEN
        RAISE EXCEPTION 'Expected BF003, got %', v_error;
    END IF;

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900001 AND book_id = 900001;

    IF v_qty <> 5 THEN
        RAISE EXCEPTION 'Expected warehouse stock 5, got %', v_qty;
    END IF;

    SELECT status INTO v_status
    FROM shipments WHERE id = v_inbound_b;

    IF v_status <> 'in_transit' THEN
        RAISE EXCEPTION 'Shipment B state changed unexpectedly';
    END IF;

    RAISE NOTICE 'PASS: inbound lifecycle and receive key conflict';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 5: Sale idempotency conflict';

    v_sale_id := create_sale(
        '50000000-0000-0000-0000-000000000001'::UUID,
        900002, 900001, 2
    );

    v_error := NULL;

    BEGIN
        PERFORM create_sale(
            '50000000-0000-0000-0000-000000000001'::UUID,
            900002, 900001, 3
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF003' THEN
        RAISE EXCEPTION 'Expected BF003, got %', v_error;
    END IF;

    SELECT COUNT(*) INTO v_count
    FROM sales
    WHERE idempotency_key =
        '50000000-0000-0000-0000-000000000001'::UUID;

    IF v_count <> 1 THEN
        RAISE EXCEPTION 'Sale key conflict created duplicate sale';
    END IF;

    SELECT qty INTO v_qty
    FROM inventory
    WHERE location_id = 900002 AND book_id = 900001;

    IF v_qty <> 18 THEN
        RAISE EXCEPTION 'Expected store stock 18, got %', v_qty;
    END IF;

    RAISE NOTICE 'PASS: sale idempotency conflict';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 6: Invalid shipment items';

    -- Empty array.
    v_error := NULL;

    BEGIN
        PERFORM *
        FROM create_shipment(
            '20000000-0000-0000-0000-000000000006'::UUID,
            'transfer', NULL, 900001, 900002, '[]'::JSONB
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF004' THEN
        RAISE EXCEPTION 'Expected BF004 for empty items, got %', v_error;
    END IF;

    -- Zero quantity.
    v_error := NULL;

    BEGIN
        PERFORM *
        FROM create_shipment(
            '20000000-0000-0000-0000-000000000007'::UUID,
            'transfer', NULL, 900001, 900002,
            '[{"book_id":900001,"qty":0}]'::JSONB
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF004' THEN
        RAISE EXCEPTION 'Expected BF004 for zero qty, got %', v_error;
    END IF;

    -- Fractional quantity.
    v_error := NULL;

    BEGIN
        PERFORM *
        FROM create_shipment(
            '20000000-0000-0000-0000-000000000008'::UUID,
            'transfer', NULL, 900001, 900002,
            '[{"book_id":900001,"qty":1.5}]'::JSONB
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF004' THEN
        RAISE EXCEPTION 'Expected BF004 for fractional qty, got %', v_error;
    END IF;

    -- Duplicate book IDs.
    v_error := NULL;

    BEGIN
        PERFORM *
        FROM create_shipment(
            '20000000-0000-0000-0000-000000000009'::UUID,
            'transfer', NULL, 900001, 900002,
            '[
                {"book_id":900001,"qty":1},
                {"book_id":900001,"qty":2}
            ]'::JSONB
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF004' THEN
        RAISE EXCEPTION 'Expected BF004 for duplicate books, got %', v_error;
    END IF;

    RAISE NOTICE 'PASS: invalid shipment items';

    -- --------------------------------------------------------

    RAISE NOTICE 'EDGE TEST 7: Invalid state transition';

    v_error := NULL;

    BEGIN
        PERFORM *
        FROM dispatch_shipment(
            '30000000-0000-0000-0000-000000000005'::UUID,
            v_inbound_a
        );
    EXCEPTION WHEN OTHERS THEN
        GET STACKED DIAGNOSTICS v_error = RETURNED_SQLSTATE;
    END;

    IF v_error IS DISTINCT FROM 'BF005' THEN
        RAISE EXCEPTION 'Expected BF005, got %', v_error;
    END IF;

    RAISE NOTICE 'PASS: invalid state transition';

    RAISE NOTICE 'ALL EDGE CASE TESTS PASSED';
END;
$$;
