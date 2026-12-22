"""Column keys are arbitrary JSON strings, including imported display names."""

from uuid import UUID

import pytest

from backend.services import mini_program_query, table_service
from backend.services.files_tree_service import _strip_html
from backend.services.row_validation import RowValidationError, validate_row_data

from .conftest import unique_name


async def test_schema_keys_are_values_in_pages_counts_search_and_aggregates(client):
    response = await client.post(
        "/api/v1/users/register", json={"name": unique_name(), "password": "securepassword1"}
    )
    owner = UUID(response.json()["id"])
    title, price = "Editor's pick", 'Cost "USD"'
    columns = [
        {"id": title, "name": "Title", "type": "text"},
        {"id": price, "name": "Price", "type": "number"},
        {"id": "notes", "name": "Notes", "type": "text"},
    ]
    table = await table_service.create_table(owner, "Books", "", columns, owner)
    tid = table["id"]
    await table_service.create_rows_batch(
        tid,
        [
            {title: "A tale", price: 10},
            {title: "B tale", price: 20},
            {title: "C tale", price: 30, "notes": "archived"},
        ],
        owner,
    )
    filters = [
        {"column_id": "notes", "op": "is_empty"},
        {"column_id": title, "op": "contains", "value": "tale"},
        {"column_id": price, "op": "gte", "value": 10},
    ]
    rows, total = await table_service.list_rows(tid, filters, title, "desc", limit=1)
    assert total == 2 and rows[0]["data"][title] == "B tale"
    assert await table_service.list_rows(tid, filters, title, limit=0) == ([], 2)
    hits, count = await table_service.search_rows(tid, "B tale")
    assert count == 1 and hits[0]["data"][price] == 20
    stats = await table_service.summarize_rows(tid, filters)
    assert stats["total_rows"] == 2
    assert stats["columns"][title]["filled"] == 2
    assert stats["columns"][price] == {
        "name": "Price",
        "filled": 2,
        "sum": 30,
        "avg": 15,
        "min": 10,
        "max": 20,
    }
    view = {"filters": filters, "sort_by": title, "sort_order": "desc"}
    page = await mini_program_query.query_rows(tid, {}, view=view, limit=1)
    assert page["total"] == 2 and page["rows"][0]["data"][title] == "B tale"


def test_text_index_keeps_unclosed_markup():
    assert _strip_html("<p>one</p> <> two <unfinished") == " one  <> two <unfinished"
    text = "<" * 50000
    assert _strip_html(text) == text


def test_email_requires_a_domain_separator_and_no_whitespace():
    columns = [{"id": "email", "name": "Email", "type": "email"}]
    for address in ("a@b", "a@.b", "a@b.", "a@b.c\n", "a@b@c.d", "a@" + "." * 50000 + " "):
        with pytest.raises(RowValidationError):
            validate_row_data(columns, {"email": address})
    data = {"email": "someone+test@work.example.org"}
    assert validate_row_data(columns, data) == data
