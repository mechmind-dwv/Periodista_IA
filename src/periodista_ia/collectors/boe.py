"""BOE collector (Boletín Oficial del Estado, open-data API).

Source facts, verified 2026-12-27 (see docs/SOURCES.md for caveats):
- daily summary: GET https://boe.es/datosabiertos/api/boe/sumario/AAAAMMDD
  with `Accept: application/json` (or application/xml); only GET is allowed;
- reuse is allowed with attribution (BOE legal notice, in force since 2024-06-28).

Raw responses go to the evidence vault byte-for-byte; parsing never alters them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

from ..fetcher import Fetcher, FetchError
from ..vault import Evidence, Vault

COLLECTOR_NAME = "boe"
COLLECTOR_VERSION = "0.1.0"
API_BASE = "https://boe.es/datosabiertos/api/boe"
ALLOWED_HOSTS = ("boe.es", "www.boe.es")
ATTRIBUTION = (
    "Fuente de los datos: Agencia Estatal Boletín Oficial del Estado (https://www.boe.es). "
    "Si se modifican o derivan: «Basado en datos de la Agencia Estatal Boletín Oficial del "
    "Estado». Solo el texto de las ediciones oficiales publicadas tiene carácter auténtico."
)


class ParseError(ValueError):
    """The response does not have the documented structure."""


@dataclass(frozen=True)
class SumarioItem:
    identificador: str
    titulo: str
    seccion_codigo: str | None
    seccion_nombre: str | None
    departamento: str | None
    epigrafe: str | None
    url_pdf: str | None
    url_html: str | None
    url_xml: str | None


@dataclass(frozen=True)
class SumarioResult:
    evidence: Evidence
    items: list[SumarioItem]


@dataclass(frozen=True)
class DocumentsResult:
    stored: list[Evidence]
    failed: list[tuple[str, str]]  # (identificador, reason)


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _url(value) -> str | None:
    if isinstance(value, dict):
        value = value.get("texto")
    return value if isinstance(value, str) and value.strip() else None


def parse_sumario(body: bytes) -> list[SumarioItem]:
    try:
        doc = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ParseError(f"response is not valid JSON: {exc}") from exc
    if not isinstance(doc, dict):
        raise ParseError("unexpected top-level JSON type")
    status = doc.get("status")
    if not isinstance(status, dict) or str(status.get("code")) != "200":
        raise ParseError(f"API status is not 200: {status!r}")
    try:
        diarios = _as_list(doc["data"]["sumario"]["diario"])
    except (KeyError, TypeError) as exc:
        raise ParseError("missing data.sumario.diario") from exc

    items: list[SumarioItem] = []
    for diario in diarios:
        for seccion in _as_list(diario.get("seccion")):
            for dep in _as_list(seccion.get("departamento")):
                groups = _as_list(dep.get("epigrafe")) or [None]
                for epi in groups:
                    source = epi if epi is not None else dep
                    for raw in _as_list(source.get("item")):
                        ident = raw.get("identificador")
                        if not isinstance(ident, str) or not ident.strip():
                            raise ParseError("item without identificador")
                        items.append(
                            SumarioItem(
                                identificador=ident,
                                titulo=str(raw.get("titulo") or ""),
                                seccion_codigo=seccion.get("codigo"),
                                seccion_nombre=seccion.get("nombre"),
                                departamento=dep.get("nombre"),
                                epigrafe=epi.get("nombre") if epi else None,
                                url_pdf=_url(raw.get("url_pdf")),
                                url_html=_url(raw.get("url_html")),
                                url_xml=_url(raw.get("url_xml")),
                            )
                        )
    return items


class BoeCollector:
    def __init__(self, vault: Vault, fetcher: Fetcher | None = None) -> None:
        self._vault = vault
        self._fetcher = fetcher or Fetcher(allowed_hosts=ALLOWED_HOSTS)

    def collect_sumario(self, day: date) -> SumarioResult | None:
        """Archive the BOE summary of `day`. Returns None if none was published."""
        url = f"{API_BASE}/sumario/{day:%Y%m%d}"
        resp = self._fetcher.get(url, accept="application/json")
        if resp.status == 404:
            return None
        if resp.status != 200:
            raise FetchError(f"unexpected status {resp.status} for {url}")
        items = parse_sumario(resp.body)  # validate before archiving
        evidence = self._vault.add(
            resp.body,
            source_url=url,
            collector=COLLECTOR_NAME,
            collector_version=COLLECTOR_VERSION,
        )
        return SumarioResult(evidence, items)

    def collect_documents(
        self, items: list[SumarioItem], *, limit: int | None = None
    ) -> DocumentsResult:
        """Archive the XML of each item. Individual failures are reported, not raised."""
        stored: list[Evidence] = []
        failed: list[tuple[str, str]] = []
        for item in items[:limit]:
            if not item.url_xml:
                failed.append((item.identificador, "no XML url"))
                continue
            try:
                resp = self._fetcher.get(item.url_xml, accept="application/xml")
                if resp.status != 200:
                    failed.append((item.identificador, f"status {resp.status}"))
                    continue
                stored.append(
                    self._vault.add(
                        resp.body,
                        source_url=item.url_xml,
                        collector=COLLECTOR_NAME,
                        collector_version=COLLECTOR_VERSION,
                    )
                )
            except (FetchError, ValueError) as exc:
                failed.append((item.identificador, str(exc)))
        return DocumentsResult(stored, failed)
