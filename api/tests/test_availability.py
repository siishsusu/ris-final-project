from unittest.mock import MagicMock

import psycopg
import pytest
from redis.exceptions import TimeoutError

from api.availability_cache import AvailabilityCache
from api.main import app


@pytest.mark.parametrize("rows", [[(10, 10), (20, 0)], []])
def test_known_book(server, rows):
    client, pool = server
    execute = pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchall.return_value = rows
    response = client.get("/books/101/availability")
    assert response.status_code == 200
    assert response.headers["X-Availability-Source"] == "postgresql"
    assert response.json() == [{"location_id": loc, "qty": qty} for loc, qty in rows]
    assert execute.call_args.args[1] == (101,)


def test_unknown_book(server):
    client, pool = server

    class UnknownBook(psycopg.Error):
        sqlstate = "BF001"

    pool.connection.return_value.__enter__.return_value.execute.side_effect = UnknownBook()
    response = client.get("/books/999/availability")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found"}}


@pytest.mark.parametrize("book_id", ["abc", "0", str(2**63)])
def test_invalid_book_id(server, book_id):
    client, pool = server
    response = client.get(f"/books/{book_id}/availability")
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}
    pool.connection.assert_not_called()


def test_database_unavailable(server):
    client, pool = server
    pool.connection.side_effect = psycopg.OperationalError()
    response = client.get("/books/101/availability")
    assert response.status_code == 503
    assert response.json() == {"error": {"code": "database_unavailable"}}


@pytest.fixture
def cached_server(server):
    client, pool = server
    cache_client = MagicMock()
    app.state.availability_cache = AvailabilityCache(cache_client, ttl_seconds=5)
    execute = pool.connection.return_value.__enter__.return_value.execute
    return client, execute, cache_client


def test_cache_miss_stores_stock_and_hit_avoids_postgresql(cached_server):
    client, execute, cache = cached_server
    stock = [{"location_id": 20, "qty": 0}]
    execute.return_value.fetchall.return_value = [(20, 0)]
    cache.get.return_value = None

    first = client.get("/books/101/availability")

    assert first.status_code == 200
    assert first.json() == stock
    assert first.headers["X-Availability-Source"] == "postgresql"
    key, value = cache.set.call_args.args
    assert key == "bookflow:availability:v1:101"
    assert cache.set.call_args.kwargs == {"ex": 5}

    cache.get.return_value = value
    second = client.get("/books/101/availability")

    assert second.json() == stock
    assert second.headers["X-Availability-Source"] == "redis"
    execute.assert_called_once()
    cache.set.assert_called_once()


def test_read_after_key_expires_refills_from_postgresql(cached_server):
    client, execute, cache = cached_server
    cache.get.side_effect = [b'[{"location_id":20,"qty":2}]', None]
    execute.return_value.fetchall.return_value = [(20, 1)]

    assert client.get("/books/101/availability").json() == [{"location_id": 20, "qty": 2}]
    assert client.get("/books/101/availability").json() == [{"location_id": 20, "qty": 1}]
    execute.assert_called_once()
    cache.set.assert_called_once()


@pytest.mark.parametrize("redis_failure", ["get", "set"])
def test_redis_errors_fall_back_to_postgresql(cached_server, redis_failure):
    client, execute, cache = cached_server
    execute.return_value.fetchall.return_value = [(20, 2)]
    cache.get.return_value = None
    getattr(cache, redis_failure).side_effect = TimeoutError()

    response = client.get("/books/101/availability")

    assert response.status_code == 200
    assert response.headers["X-Availability-Source"] == "postgresql"
    assert response.json() == [{"location_id": 20, "qty": 2}]
    execute.assert_called_once()
    if redis_failure == "get":
        cache.set.assert_not_called()


def test_malformed_cache_value_is_replaced(cached_server):
    client, execute, cache = cached_server
    cache.get.return_value = b"invalid json"
    execute.return_value.fetchall.return_value = [(20, 2)]

    response = client.get("/books/101/availability")

    assert response.status_code == 200
    assert response.json() == [{"location_id": 20, "qty": 2}]
    assert response.headers["X-Availability-Source"] == "postgresql"
    cache.set.assert_called_once()


def test_unknown_book_is_not_cached(cached_server):
    client, execute, cache = cached_server
    cache.get.return_value = None

    class UnknownBook(psycopg.Error):
        sqlstate = "BF001"

    execute.side_effect = UnknownBook()
    response = client.get("/books/999/availability")

    assert response.status_code == 404
    cache.set.assert_not_called()


def test_cache_disabled_does_not_open_redis(server):
    client, _ = server
    assert app.state.availability_cache is None
    assert client.get("/books/101/availability").headers["X-Availability-Source"] == "postgresql"
