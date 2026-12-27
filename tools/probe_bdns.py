"""Probe the BDNS API: verify the source BEFORE writing its collector.

- Respects robots.txt, 2 s between requests, identifies the project (Fetcher).
- Archives only the public API specification (OpenAPI) in the vault.
- For data endpoints it prints the STRUCTURE only (field names and types) and
  stores nothing: responses may contain beneficiary personal data, and no
  collector may keep it until the natural-person filter exists and is tested.

Run:  PYTHONPATH=src python3 tools/probe_bdns.py
"""

from __future__ import annotations

import json

from periodista_ia.fetcher import Fetcher, FetchError
from periodista_ia.shape import shape, summarize_openapi
from periodista_ia.vault import Vault

HOST = "www.infosubvenciones.es"
BASE = f"https://{HOST}/bdnstrans"
SPEC_URL = f"{BASE}/estaticos/doc/snpsap-api.json"
DATA_URLS = [
    ("convocatorias/ultimas", f"{BASE}/api/convocatorias/ultimas?page=0&pageSize=1"),
    ("concesiones/busqueda", f"{BASE}/api/concesiones/busqueda?page=0&pageSize=1"),
]


def _get(fetcher: Fetcher, url: str):
    try:
        resp = fetcher.get(url, accept="application/json")
    except FetchError as exc:
        print(f"  FetchError: {exc}")
        return None
    print(f"  status: {resp.status}  bytes: {len(resp.body)}")
    return resp if resp.status == 200 else None


def main() -> None:
    fetcher = Fetcher(allowed_hosts=[HOST], min_interval=2.0)
    vault = Vault("vault_data")

    print(f"== OpenAPI spec: {SPEC_URL}")
    resp = _get(fetcher, SPEC_URL)
    if resp is not None:
        vault.add(resp.body, source_url=SPEC_URL, collector="probe-bdns",
                  collector_version="0.1.0")
        try:
            spec = json.loads(resp.body)
        except ValueError:
            print("  (not JSON)")
        else:
            for line in summarize_openapi(spec):
                print("  " + line)

    for name, url in DATA_URLS:
        print(f"\n== {name}: {url}")
        resp = _get(fetcher, url)
        if resp is None:
            continue
        try:
            doc = json.loads(resp.body)
        except ValueError:
            print("  (not JSON)")
            continue
        print(json.dumps(shape(doc), indent=2, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()
