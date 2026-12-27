import json

import pytest

from periodista_ia.shape import shape, summarize_openapi


def test_scalars_are_reported_as_type_names():
    assert shape("x") == "str"
    assert shape(3) == "int"
    assert shape(2.5) == "float"
    assert shape(True) == "bool"  # bool must not be reported as int
    assert shape(None) == "null"


def test_values_never_leak():
    doc = {
        "beneficiario": "SECRETO Juan Pérez",
        "nif": 12345678,
        "items": [{"importe": 99.5, "nota": "SECRETO"}],
    }
    text = json.dumps(shape(doc), ensure_ascii=False)
    assert "SECRETO" not in text and "12345678" not in text and "99.5" not in text
    assert "beneficiario" in text and "importe" in text  # field names are kept


def test_list_reports_length_and_first_item_shape():
    assert shape([{"a": 1}, {"a": 2}, {"a": 3}]) == {"list[3]": {"a": "int"}}
    assert shape([]) == "list[0]"


def test_depth_limit_stops_descending():
    deep = {"a": {"b": {"c": {"d": "x"}}}}
    assert shape(deep, depth=2) == {"a": {"b": "dict[1]"}}
    assert shape({"a": [1, 2]}, depth=1) == {"a": "list[2]"}


def test_unknown_type_name():
    assert shape(object()) == "object"


def test_summarize_openapi_lists_operations_and_parameters():
    spec = {
        "paths": {
            "/b": {"get": {"parameters": [{"name": "page"}, {"name": "pageSize"}]}},
            "/a": {
                "get": {"parameters": [{"$ref": "#/components/parameters/Fecha"}]},
                "parameters": [{"name": "ignored-path-level"}],
            },
        }
    }
    assert summarize_openapi(spec) == [
        "GET /a (#/components/parameters/Fecha)",
        "GET /b (page, pageSize)",
    ]


@pytest.mark.parametrize("bad", [None, [], {}, {"paths": []}, {"paths": {"/x": "no"}}, "txt"])
def test_summarize_openapi_tolerates_garbage(bad):
    assert summarize_openapi(bad) == []
