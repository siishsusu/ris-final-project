SELECT
    b.id AS book_id,
    b.title,
    l.id AS location_id,
    l.name AS location_name,
    COALESCE(i.qty, 0) AS qty
FROM books b
JOIN locations l ON l.id = %(location_id)s
LEFT JOIN inventory i
    ON i.book_id = b.id
    AND i.location_id = l.id
WHERE b.id = %(book_id)s;

UPDATE inventory
SET
    qty = qty - %(quantity)s,
    updated_at = NOW()
WHERE location_id = %(location_id)s
  AND book_id = %(book_id)s
  AND qty >= %(quantity)s
RETURNING qty;

SELECT
    b.id,
    b.title,
    l.name AS location,
    i.qty
FROM inventory i
JOIN books b ON b.id = i.book_id
JOIN locations l ON l.id = i.location_id
WHERE i.qty < 5
ORDER BY i.qty ASC;

SELECT COUNT(*) AS negative_rows
FROM inventory
WHERE qty < 0;

SELECT
    book_id,
    location_id,
    COUNT(*) AS sales_count,
    SUM(quantity) AS units_sold
FROM sales
GROUP BY book_id, location_id
ORDER BY units_sold DESC;
