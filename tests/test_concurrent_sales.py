import os
from concurrent.futures import ThreadPoolExecutor

import httpx


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)

LOCATION_ID = int(
    os.getenv("LOCATION_ID", "4")
)

BOOK_ID = int(
    os.getenv("BOOK_ID", "1")
)

REQUESTS = int(
    os.getenv("REQUESTS", "100")
)

INITIAL_STOCK = int(
    os.getenv("INITIAL_STOCK", "10")
)


def send_sale(index):

    payload = {
        "idempotency_key": f"concurrency-test-{index}",
        "location_id": LOCATION_ID,
        "book_id": BOOK_ID,
        "quantity": 1
    }

    try:

        response = httpx.post(
            f"{API_URL}/sales",
            json=payload,
            timeout=30
        )

        return response.status_code

    except httpx.HTTPError as error:

        print(f"Request {index} failed: {error}")

        return 0


def main():

    with ThreadPoolExecutor(
        max_workers=REQUESTS
    ) as executor:

        statuses = list(
            executor.map(
                send_sale,
                range(REQUESTS)
            )
        )

    success_count = statuses.count(201)
    conflict_count = statuses.count(409)

    other_count = (
        len(statuses)
        - success_count
        - conflict_count
    )

    expected_success = min(
        REQUESTS,
        INITIAL_STOCK
    )

    print("-----------------------------------")
    print("Concurrent sales test")
    print("-----------------------------------")

    print(f"Total requests: {REQUESTS}")
    print(f"Successful sales: {success_count}")
    print(f"Stock conflicts: {conflict_count}")
    print(f"Other responses: {other_count}")

    print(
        f"Expected successful sales: {expected_success}"
    )

    assert success_count == expected_success

    assert conflict_count == (
        REQUESTS - expected_success
    )

    assert other_count == 0

    print("TEST PASSED")


if __name__ == "__main__":
    main()
