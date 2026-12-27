"""Evidence vault: content-addressed, append-only, integrity-checked.

Raw documents are stored by SHA-256. Every retrieval is logged in an
append-only SQLite table (UPDATE and DELETE are blocked by triggers).
Note: triggers stop accidental or application-level edits; they do not stop
someone with filesystem access from dropping the table. Back up the vault
and publish periodic hashes of the log if stronger guarantees are needed.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import sqlite3
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256 TEXT NOT NULL,
    size INTEGER NOT NULL,
    source_url TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    collector TEXT NOT NULL,
    collector_version TEXT NOT NULL,
    snapshot_url TEXT
);
CREATE TRIGGER IF NOT EXISTS evidence_no_update
BEFORE UPDATE ON evidence
BEGIN SELECT RAISE(ABORT, 'evidence log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS evidence_no_delete
BEFORE DELETE ON evidence
BEGIN SELECT RAISE(ABORT, 'evidence log is append-only'); END;
"""


class IntegrityError(Exception):
    """A stored document does not match its recorded hash, or is missing."""


@dataclass(frozen=True)
class Evidence:
    id: int
    sha256: str
    size: int
    source_url: str
    retrieved_at: str
    collector: str
    collector_version: str
    snapshot_url: str | None


def _check_sha256(value: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.match(value):
        raise ValueError("sha256 must be 64 lowercase hex characters")
    return value


def _normalize_ws(text: str) -> str:
    return " ".join(text.split())


class Vault:
    def __init__(self, root: str | os.PathLike[str]) -> None:
        self.root = Path(root)
        self._blobs = self.root / "blobs"
        self._blobs.mkdir(parents=True, exist_ok=True)
        self._db_path = self.root / "evidence.sqlite3"
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    @contextlib.contextmanager
    def _connect(self):
        conn = sqlite3.connect(self._db_path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _blob_path(self, sha256: str) -> Path:
        _check_sha256(sha256)
        return self._blobs / sha256[:2] / sha256[2:]

    def add(
        self,
        content: bytes,
        *,
        source_url: str,
        collector: str,
        collector_version: str,
        retrieved_at: datetime | None = None,
        snapshot_url: str | None = None,
    ) -> Evidence:
        if not isinstance(content, (bytes, bytearray)) or len(content) == 0:
            raise ValueError("content must be non-empty bytes")
        for name, value in (
            ("source_url", source_url),
            ("collector", collector),
            ("collector_version", collector_version),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} is required")
        if retrieved_at is None:
            retrieved_at = datetime.now(UTC)
        if retrieved_at.tzinfo is None:
            raise ValueError("retrieved_at must be timezone-aware")
        retrieved_utc = retrieved_at.astimezone(UTC).isoformat()

        data = bytes(content)
        digest = hashlib.sha256(data).hexdigest()
        self._store_blob(digest, data)

        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO evidence (sha256, size, source_url, retrieved_at,"
                " collector, collector_version, snapshot_url)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    digest,
                    len(data),
                    source_url,
                    retrieved_utc,
                    collector,
                    collector_version,
                    snapshot_url,
                ),
            )
            entry_id = cur.lastrowid
        return Evidence(
            entry_id,
            digest,
            len(data),
            source_url,
            retrieved_utc,
            collector,
            collector_version,
            snapshot_url,
        )

    def _store_blob(self, digest: str, data: bytes) -> None:
        path = self._blob_path(digest)
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise IntegrityError(f"existing blob {digest} is corrupted")
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp, 0o444)
            os.replace(tmp, path)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
            raise

    def get_bytes(self, sha256: str) -> bytes:
        path = self._blob_path(sha256)
        try:
            data = path.read_bytes()
        except FileNotFoundError as exc:
            raise IntegrityError(f"blob {sha256} is missing") from exc
        if hashlib.sha256(data).hexdigest() != sha256:
            raise IntegrityError(f"blob {sha256} does not match its hash")
        return data

    def entries(self) -> list[Evidence]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, sha256, size, source_url, retrieved_at, collector,"
                " collector_version, snapshot_url FROM evidence ORDER BY id"
            ).fetchall()
        return [Evidence(*row) for row in rows]

    def verify_all(self) -> list[str]:
        """Return hashes whose blob is missing or corrupted (empty = all good)."""
        bad: list[str] = []
        for digest in sorted({e.sha256 for e in self.entries()}):
            try:
                self.get_bytes(digest)
            except IntegrityError:
                bad.append(digest)
        return bad

    def contains_quote(self, sha256: str, quote: str) -> bool:
        """True if `quote` appears literally in the document (whitespace-collapsed)."""
        if not quote or not quote.strip():
            return False
        try:
            text = self.get_bytes(sha256).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("document is not UTF-8 text; extract text first") from exc
        return _normalize_ws(quote) in _normalize_ws(text)
