"""BOE collector tests.

The JSON below is a SYNTHETIC fixture built from the documented structure of the
BOE summary API (docs/SOURCES.md). It is not real BOE data.
"""

import json
from datetime import date

import pytest

from helpers import FakeClock, FakeTransport
from periodista_ia.collectors.boe import (
    ATTRIBUTION,
    COLLECTOR_NAME,
    BoeCollector,
    ParseError,
    parse_sumario,
)
from periodista_ia.fetcher import Fetcher, FetchError, Response
from periodista_ia.vault import Vault

SUMARIO_URL = "https://boe.es/datosabiertos/api/boe/sumario/20240529"
ROBOTS_URL = "https://boe.es/robots.txt"


def _item(n: int, **extra) -> dict:
    base = {
        "identificador": f"BOE-A-2024-{n}",
        "titulo": f"Resolución número {n}",
        "url_pdf": {"szBytes": "1", "szKBytes": "1", "texto": f"https://www.boe.es/pdf/{n}.pdf"},
        "url_html": f"https://www.boe.es/diario_boe/txt.php?id=BOE-A-2024-{n}",
        "url_xml": f"https://www.boe.es/diario_boe/xml.php?id=BOE-A-2024-{n}",
    }
    base.update(extra)
    return base


def _sumario(**overrides) -> dict:
    doc = {
        "status": {"code": "200", "text": "ok"},
        "data": {
            "sumario": {
                "metadatos": {"publicacion": "BOE", "fecha_publicacion": "20240529"},
                "diario": [
                    {
                        "numero": "130",
                        "seccion": [
                            {  # departamento list + epigrafe list + item list
                                "codigo": "1",
                                "nombre": "I. Disposiciones generales",
                                "departamento": [
                                    {
                                        "codigo": "10",
                                        "nombre": "MINISTERIO A",
                                        "epigrafe": [{"nombre": "Impuestos", "item": [_item(1)]}],
                                    }
                                ],
                            },
                            {  # epigrafe with a single item given as an object
                                "codigo": "3",
                                "nombre": "III. Otras disposiciones",
                                "departamento": [
                                    {
                                        "codigo": "11",
                                        "nombre": "MINISTERIO B",
                                        "epigrafe": [{"nombre": "Subvenciones", "item": _item(2)}],
                                    }
                                ],
                            },
                            {  # single departamento object, items directly under it
                                "codigo": "4",
                                "nombre": "IV. Administración de Justicia",
                                "departamento": {
                                    "codigo": "12",
                                    "nombre": "TRIBUNAL C",
                                    "item": [_item(3), _item(4, url_xml=None)],
                                },
                            },
                        ],
                    }
                ],
            }
        },
    }
    doc.update(overrides)
    return doc


def _body(doc=None) -> bytes:
    return json.dumps(doc or _sumario()).encode("utf-8")


def _collector(tmp_path, routes, **fetch_kw):
    transport = FakeTransport({ROBOTS_URL: Response(404, b""), **routes})
    fetcher = Fetcher(allowed_hosts=["boe.es", "www.boe.es"], transport=transport,
                      min_interval=0, **fetch_kw)
    vault = Vault(tmp_path)
    return BoeCollector(vault, fetcher), vault, transport


# ---- parsing -------------------------------------------------------------------------


def test_parse_handles_all_documented_shapes():
    items = parse_sumario(_body())
    assert [i.identificador for i in items] == [f"BOE-A-2024-{n}" for n in (1, 2, 3, 4)]
    first, second, third, fourth = items
    assert first.seccion_nombre == "I. Disposiciones generales"
    assert first.departamento == "MINISTERIO A"
    assert first.epigrafe == "Impuestos"
    assert first.url_pdf == "https://www.boe.es/pdf/1.pdf"
    assert second.epigrafe == "Subvenciones"
    assert third.epigrafe is None and third.departamento == "TRIBUNAL C"
    assert fourth.url_xml is None


@pytest.mark.parametrize("body", [b"no es json", b"[]", b'"x"', b"\xff\xfe"])
def test_parse_rejects_non_json_or_wrong_type(body):
    with pytest.raises(ParseError):
        parse_sumario(body)


def test_parse_rejects_error_status():
    with pytest.raises(ParseError, match="status"):
        parse_sumario(_body(_sumario(status={"code": "404", "text": "not found"})))


def test_parse_rejects_missing_structure():
    with pytest.raises(ParseError, match="diario"):
        parse_sumario(_body({"status": {"code": "200"}, "data": {}}))


def test_parse_rejects_item_without_identifier():
    doc = _sumario()
    doc["data"]["sumario"]["diario"][0]["seccion"][0]["departamento"][0]["epigrafe"][0][
        "item"
    ] = [{"titulo": "sin id"}]
    with pytest.raises(ParseError, match="identificador"):
        parse_sumario(_body(doc))


# ---- collecting ----------------------------------------------------------------------


def test_collect_sumario_archives_raw_bytes_with_provenance(tmp_path):
    body = _body()
    collector, vault, transport = _collector(tmp_path, {SUMARIO_URL: Response(200, body)})
    result = collector.collect_sumario(date(2024, 5, 29))
    assert result is not None and len(result.items) == 4
    assert vault.get_bytes(result.evidence.sha256) == body  # byte-for-byte
    assert result.evidence.source_url == SUMARIO_URL
    assert result.evidence.collector == COLLECTOR_NAME
    sumario_calls = [c for c in transport.calls if c[0] == SUMARIO_URL]
    assert sumario_calls[0][1]["Accept"] == "application/json"


def test_no_publication_day_returns_none_and_stores_nothing(tmp_path):
    collector, vault, _ = _collector(tmp_path, {SUMARIO_URL: Response(404, b"")})
    assert collector.collect_sumario(date(2024, 5, 29)) is None
    assert vault.entries() == []


@pytest.mark.parametrize("status", [302, 403, 500, 503])
def test_unexpected_status_raises_and_stores_nothing(tmp_path, status):
    collector, vault, _ = _collector(tmp_path, {SUMARIO_URL: Response(status, b"x")})
    with pytest.raises(FetchError):
        collector.collect_sumario(date(2024, 5, 29))
    assert vault.entries() == []


def test_invalid_body_is_not_archived(tmp_path):
    collector, vault, _ = _collector(tmp_path, {SUMARIO_URL: Response(200, b"<html>mantenimiento")})
    with pytest.raises(ParseError):
        collector.collect_sumario(date(2024, 5, 29))
    assert vault.entries() == []


def test_robots_disallow_prevents_any_api_call(tmp_path):
    routes = {ROBOTS_URL: Response(200, b"User-agent: *\nDisallow: /datosabiertos/\n"),
              SUMARIO_URL: Response(200, _body())}
    transport = FakeTransport(routes)
    fetcher = Fetcher(allowed_hosts=["boe.es"], transport=transport, min_interval=0)
    collector = BoeCollector(Vault(tmp_path), fetcher)
    with pytest.raises(FetchError, match="robots"):
        collector.collect_sumario(date(2024, 5, 29))
    assert SUMARIO_URL not in transport.urls


def test_requests_are_rate_limited(tmp_path):
    clock = FakeClock()
    doc_urls = {f"https://www.boe.es/diario_boe/xml.php?id=BOE-A-2024-{n}": Response(200, b"<x/>")
                for n in (1, 2)}
    collector, _, _ = _collector(
        tmp_path,
        {SUMARIO_URL: Response(200, _body()), **doc_urls},
        sleep=clock.sleep,
        clock=clock.clock,
    )
    collector._fetcher._min_interval = 1.5  # noqa: SLF001
    result = collector.collect_sumario(date(2024, 5, 29))
    collector.collect_documents(result.items, limit=2)
    assert clock.sleeps and all(s == pytest.approx(1.5) for s in clock.sleeps)


# ---- documents -----------------------------------------------------------------------


def test_collect_documents_archives_each_xml_and_reports_failures(tmp_path):
    ok_url = "https://www.boe.es/diario_boe/xml.php?id=BOE-A-2024-1"
    missing_url = "https://www.boe.es/diario_boe/xml.php?id=BOE-A-2024-2"
    boom_url = "https://www.boe.es/diario_boe/xml.php?id=BOE-A-2024-3"
    routes = {
        SUMARIO_URL: Response(200, _body()),
        ok_url: Response(200, b"<documento>texto</documento>"),
        missing_url: Response(404, b""),
        boom_url: OSError("timeout"),
    }
    collector, vault, _ = _collector(tmp_path, routes)
    items = collector.collect_sumario(date(2024, 5, 29)).items
    result = collector.collect_documents(items)
    assert [e.source_url for e in result.stored] == [ok_url]
    assert vault.get_bytes(result.stored[0].sha256) == b"<documento>texto</documento>"
    reasons = dict(result.failed)
    assert "404" in reasons["BOE-A-2024-2"]
    assert "timeout" in reasons["BOE-A-2024-3"]
    assert reasons["BOE-A-2024-4"] == "no XML url"


def test_collect_documents_never_leaves_the_allowlist(tmp_path):
    evil = _item(9, url_xml="https://evil.example/xml?id=1")
    doc = _sumario()
    doc["data"]["sumario"]["diario"][0]["seccion"][2]["departamento"]["item"] = [evil]
    collector, _, transport = _collector(tmp_path, {SUMARIO_URL: Response(200, _body(doc))})
    items = collector.collect_sumario(date(2024, 5, 29)).items
    result = collector.collect_documents([i for i in items if i.identificador == "BOE-A-2024-9"])
    assert result.stored == []
    assert "allowlist" in result.failed[0][1]
    assert not any("evil.example" in u for u in transport.urls)


def test_attribution_text_is_present():
    assert "Agencia Estatal Boletín Oficial del Estado" in ATTRIBUTION
    assert "https://www.boe.es" in ATTRIBUTION
