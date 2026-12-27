import pytest

from periodista_ia.findings import Certainty, Citation, Finding
from periodista_ia.vault import Vault

TEXT = b"La sentencia firme de 2020 condena al acusado por malversacion."


@pytest.fixture
def vault_and_hash(tmp_path):
    vault = Vault(tmp_path)
    ev = vault.add(TEXT, source_url="https://e.org/s", collector="t", collector_version="1")
    return vault, ev.sha256


def _finding(sha, quote="sentencia firme de 2020", **kw):
    base = dict(
        statement="Existe una sentencia firme citada en el documento.",
        certainty=Certainty.G1,
        citations=(Citation(sha, quote),),
    )
    base.update(kw)
    return Finding(**base)


def test_finding_requires_a_citation():
    with pytest.raises(ValueError, match="citation"):
        Finding(statement="x", certainty=Certainty.G1, citations=())


def test_citation_needs_a_quote(vault_and_hash):
    _, sha = vault_and_hash
    with pytest.raises(ValueError, match="quote"):
        _finding(sha, quote="  ")


def test_statement_required(vault_and_hash):
    _, sha = vault_and_hash
    with pytest.raises(ValueError, match="statement"):
        _finding(sha, statement=" ")


@pytest.mark.parametrize("cert", [Certainty.G3, Certainty.G4, Certainty.G5, Certainty.G6])
@pytest.mark.parametrize("word", ["culpable", "corrupto", "delincuente", "Guilty"])
def test_no_guilt_language_below_judgment(vault_and_hash, cert, word):
    _, sha = vault_and_hash
    with pytest.raises(ValueError, match="guilt"):
        _finding(sha, certainty=cert, statement=f"Esta persona es {word}.")


def test_neutral_language_allowed_for_investigation(vault_and_hash):
    _, sha = vault_and_hash
    statement = "Figura como investigado en el procedimiento."
    f = _finding(sha, certainty=Certainty.G3, statement=statement)
    assert f.certainty is Certainty.G3


def test_citations_verified_true_and_false(vault_and_hash):
    vault, sha = vault_and_hash
    assert _finding(sha).citations_verified(vault)
    assert not _finding(sha, quote="frase inventada").citations_verified(vault)


def test_not_publishable_without_reviewer(vault_and_hash):
    vault, sha = vault_and_hash
    assert not _finding(sha).is_publishable(vault)
    assert not _finding(sha, reviewer="  ").is_publishable(vault)


def test_not_publishable_with_unverified_citation(vault_and_hash):
    vault, sha = vault_and_hash
    assert not _finding(sha, quote="frase inventada", reviewer="Ana").is_publishable(vault)


def test_publishable_with_reviewer_and_verified_citations(vault_and_hash):
    vault, sha = vault_and_hash
    assert _finding(sha, reviewer="Ana").is_publishable(vault)
