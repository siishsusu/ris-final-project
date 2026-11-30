import psycopg
import pytest


@pytest.mark.parametrize("rows", [[(10, 10), (20, 0)], []])
def test_known_book(server, rows):
    client, pool = server
    execute = pool.connection.return_value.__enter__.return_value.execute
    execute.return_value.fetchall.return_value = rows
    response = client.get("/books/101/availability")
    assert response.status_code == 200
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
