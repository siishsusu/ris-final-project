import os
import httpx


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)


def main():

    payload = {
        "idempotency_key": "idempotency-demo-001",
        "location_id": 4,
        "book_id": 1,
        "quantity": 1
    }

    first = httpx.post(
        f"{API_URL}/sales",
        json=payload,
        timeout=30
    )

    second = httpx.post(
        f"{API_URL}/sales",
        json=payload,
        timeout=30
    )

    print("First request:", first.status_code)
    print("Second request:", second.status_code)

    assert first.status_code == 201
    assert second.status_code == 201

    first_data = first.json()
    second_data = second.json()

    assert first_data["sale"]["id"] == (
        second_data["sale"]["id"]
    )

    assert first_data["duplicate"] is False
    assert second_data["duplicate"] is True

    modified_payload = dict(payload)
    modified_payload["quantity"] = 2

    third = httpx.post(
        f"{API_URL}/sales",
        json=modified_payload,
        timeout=30
    )

    assert third.status_code == 409

    print("Idempotency test PASSED")


if __name__ == "__main__":
    main()
