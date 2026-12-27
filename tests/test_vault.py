import hashlib
import sqlite3
from datetime import UTC, datetime

import pytest

from periodista_ia.vault import IntegrityError, Vault


def _add(vault, content=b"documento de prueba", url="https://example.org/doc"):
    return vault.add(
        content, source_url=url, collector="test", collector_version="0.0.1"
    )


def test_add_records_correct_sha256_and_metadata(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"hola")
    assert ev.sha256 == hashlib.sha256(b"hola").hexdigest()
    assert ev.size == 4
    assert ev.source_url == "https://example.org/doc"
    assert ev.retrieved_at.endswith("+00:00")


def test_roundtrip_bytes(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"\x00\x01binario")
    assert vault.get_bytes(ev.sha256) == b"\x00\x01binario"


def test_same_content_twice_logs_two_entries_one_blob(tmp_path):
    vault = Vault(tmp_path)
    a = _add(vault, b"igual", url="https://a.example/x")
    b = _add(vault, b"igual", url="https://b.example/y")
    assert a.sha256 == b.sha256
    assert [e.id for e in vault.entries()] == [a.id, b.id]
    assert len(list((tmp_path / "blobs").rglob("*"))) == 2  # one dir + one file


def test_entries_persist_after_reopen(tmp_path):
    _add(Vault(tmp_path), b"persistente")
    assert len(Vault(tmp_path).entries()) == 1


def test_log_is_append_only(tmp_path):
    vault = Vault(tmp_path)
    _add(vault)
    conn = sqlite3.connect(tmp_path / "evidence.sqlite3")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("UPDATE evidence SET source_url = 'https://evil.example'")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("DELETE FROM evidence")
    conn.close()
    assert vault.entries()[0].source_url == "https://example.org/doc"


def test_tampered_blob_is_detected(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"original")
    blob = tmp_path / "blobs" / ev.sha256[:2] / ev.sha256[2:]
    blob.chmod(0o644)
    blob.write_bytes(b"manipulado")
    with pytest.raises(IntegrityError):
        vault.get_bytes(ev.sha256)
    assert vault.verify_all() == [ev.sha256]


def test_missing_blob_is_detected(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault)
    (tmp_path / "blobs" / ev.sha256[:2] / ev.sha256[2:]).unlink()
    assert vault.verify_all() == [ev.sha256]


def test_verify_all_clean_vault(tmp_path):
    vault = Vault(tmp_path)
    _add(vault, b"uno")
    _add(vault, b"dos")
    assert vault.verify_all() == []


@pytest.mark.parametrize("bad", ["../etc/passwd", "ABC", "", "g" * 64, "a" * 63])
def test_invalid_hash_is_rejected_no_path_traversal(tmp_path, bad):
    vault = Vault(tmp_path)
    with pytest.raises(ValueError):
        vault.get_bytes(bad)


def test_naive_datetime_rejected(tmp_path):
    vault = Vault(tmp_path)
    with pytest.raises(ValueError, match="timezone"):
        vault.add(
            b"x",
            source_url="https://e.org",
            collector="t",
            collector_version="1",
            retrieved_at=datetime(2026, 1, 1),
        )


def test_aware_datetime_is_stored_in_utc(tmp_path):
    vault = Vault(tmp_path)
    ev = vault.add(
        b"x",
        source_url="https://e.org",
        collector="t",
        collector_version="1",
        retrieved_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    assert ev.retrieved_at == "2026-01-01T12:00:00+00:00"


@pytest.mark.parametrize("field", ["source_url", "collector", "collector_version"])
def test_required_metadata(tmp_path, field):
    vault = Vault(tmp_path)
    kwargs = dict(source_url="https://e.org", collector="t", collector_version="1")
    kwargs[field] = "  "
    with pytest.raises(ValueError, match=field):
        vault.add(b"x", **kwargs)


def test_empty_content_rejected(tmp_path):
    with pytest.raises(ValueError):
        _add(Vault(tmp_path), b"")


def test_quote_found_ignoring_whitespace_differences(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"El contrato\nfue adjudicado   el 3 de mayo.")
    assert vault.contains_quote(ev.sha256, "contrato fue adjudicado el 3 de mayo")


def test_quote_not_found(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"El contrato fue adjudicado.")
    assert not vault.contains_quote(ev.sha256, "fue rescindido")
    assert not vault.contains_quote(ev.sha256, "   ")


def test_quote_on_binary_document_raises(tmp_path):
    vault = Vault(tmp_path)
    ev = _add(vault, b"\xff\xfe\x00binario")
    with pytest.raises(ValueError, match="UTF-8"):
        vault.contains_quote(ev.sha256, "algo")
