import os
import psycopg


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://bookflow:bookflow@localhost:5432/bookflow"
)


def main():

    with psycopg.connect(DATABASE_URL) as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT COUNT(*)
                FROM inventory
                WHERE qty < 0
            """)

            negative_rows = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM sales
                WHERE quantity <= 0
                   OR idempotency_key = ''
            """)

            invalid_sales = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT idempotency_key
                    FROM sales
                    GROUP BY idempotency_key
                    HAVING COUNT(*) > 1
                ) duplicates
            """)

            duplicate_keys = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM inventory
            """)

            inventory_rows = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM sales
            """)

            sales_count = cur.fetchone()[0]

    print("-----------------------------------")
    print("BookFlow integrity check")
    print("-----------------------------------")

    print(f"Inventory rows: {inventory_rows}")
    print(f"Sales records: {sales_count}")
    print(f"Negative inventory rows: {negative_rows}")
    print(f"Invalid sales: {invalid_sales}")
    print(f"Duplicate idempotency keys: {duplicate_keys}")

    assert negative_rows == 0
    assert invalid_sales == 0
    assert duplicate_keys == 0

    print("ALL INVARIANTS PASSED")


if __name__ == "__main__":
    main()
