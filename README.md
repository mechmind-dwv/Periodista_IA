# 🗞️ Periodista_IA

> **An AI investigative journalist that works 24/7: it searches public sources, archives documentary evidence with a verifiable chain of custody, cross-references it, and hands a human editor well-sourced leads — never verdicts.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Design / Pre-alpha](https://img.shields.io/badge/Status-Design%20·%20Pre--alpha-yellow)](#-honest-status)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-green)](#)
[![Español](https://img.shields.io/badge/lang-Español-red.svg)](README.es.md)

---

## ⚠️ Honest status

This project is at the **design stage**. Nothing below the first row exists as working code yet.

| Area | Real status |
|---|---|
| Vision, methodology, ethics | ✅ Written ([`docs/METHODOLOGY.md`](docs/METHODOLOGY.md)) |
| Collectors (official sources) | 🟡 BOE prototype (daily summary + document XML) behind a polite fetcher (allowlist, robots.txt fail-closed, rate limit); other sources not started — see [`docs/SOURCES.md`](docs/SOURCES.md) |
| Evidence vault (SHA-256, append-only log, integrity check, quote verification) | 🟡 Prototype with tests (`src/periodista_ia/vault.py`); archive snapshots not yet |
| Findings model (certainty labels, mandatory citations, no guilt language G3–G6, human reviewer gate) | 🟡 Prototype with tests (`src/periodista_ia/findings.py`) |
| Entity extraction | ❌ Not started |
| Relationship graph | ❌ Not started |
| Scoring / explainable alerts | ❌ Not started (concepts reusable from `Inspector_IA`) |
| Human review queue | ❌ Not started |
| Scheduler (24/7 runs) | ❌ Not started |
| Test suite | 🟡 84 tests (vault, findings, fetcher, BOE collector; no test touches the network); CI fails if no tests are collected — **tests come first** (see Roadmap) |
| Legal review (GDPR, honour, presumption of innocence) | ❌ Pending, needs a qualified lawyer |

Status is updated in the same PR that changes any module.

---

## 🎯 Mission

Investigative journalism on public money and public office is slow, manual and easy to lose track of. Periodista_IA automates the **legwork** — finding, downloading, archiving, indexing, cross-referencing — so that a human journalist can spend their time on **judgement**.

It is a *lead generator with receipts*, not a judge.

## 🧭 Principles

1. **Evidence first.** Every claim the system outputs points to an archived document (SHA-256 + date + snapshot) and the exact passage that supports it. No document, no claim.
2. **Degrees of certainty.** A final court judgment is not an indictment, and neither is a press report or a statistical anomaly. Every finding carries an explicit certainty label.
3. **Human in the loop.** Nothing is marked publishable without a named human reviewer. Presumption of innocence is the default.
4. **Public sources only.** Official portals, open data, public registers, archives. No private data, no circumvention of access controls.
5. **Public office, not private life.** Subjects are public officials, parties, public bodies and legal entities. Private individuals are out of scope.
6. **Source-agnostic and party-agnostic.** Investigation targets are configuration profiles (a party, an administration, a company, a contract family), all analysed with the same engine and criteria. Comparison against a baseline is what makes an anomaly meaningful.
7. **LLMs assist, they never decide.** Language models may help summarise and extract, but every extracted fact must be verified against the source text before it enters the graph.

---

## 🏗️ Architecture (planned)

```
 Scheduler (cron / GitHub Actions)
        │
        ▼
 ┌─────────────┐   ┌───────────────┐   ┌──────────────┐
 │ Collectors  │──▶│ Evidence Vault│──▶│  Extraction  │
 │ (per source)│   │ hash+snapshot │   │ entities,    │
 └─────────────┘   │ +provenance   │   │ amounts,dates│
                   └───────────────┘   └──────┬───────┘
                                              ▼
 ┌──────────────┐   ┌───────────────┐   ┌──────────────┐
 │ Review queue │◀──│ Scoring + XAI │◀──│ Knowledge    │
 │ (human)      │   │ explainable   │   │ graph        │
 └──────┬───────┘   └───────────────┘   └──────────────┘
        ▼
  Dossier export (documents + hashes + certainty labels)
```

| Module | Responsibility |
|---|---|
| `collectors/` | One adapter per source; respects `robots.txt`, rate limits and terms of use; prefers official APIs and open data |
| `vault/` | Stores raw documents with SHA-256, retrieval date, URL, archive snapshot; append-only |
| `extract/` | Entities (office-holders, legal entities), amounts, dates, relations — each with a pointer to the source passage |
| `graph/` | Knowledge graph (NetworkX first; a graph DB only if it is ever needed) |
| `scoring/` | Explainable anomaly signals; reuses ideas from `Inspector_IA` (IRA) |
| `review/` | Human queue: confirm, reject, request more evidence |
| `export/` | Dossier with documents, hashes and certainty labels |

**Stack (initial):** Python 3.11+, SQLite → PostgreSQL, NetworkX, FastAPI, pytest. Development must stay possible from a single Android device (Termux).

## 📚 Candidate sources

All of these must be **verified for current availability, API access and reuse terms** before integration (see methodology): BOE, Plataforma de Contratación del Sector Público, BDNS (grants), Portal de Transparencia, Tribunal de Cuentas, public court-ruling databases, asset declarations of office-holders, OpenSanctions, Wikidata, Hemeroteca Digital (BNE), Internet Archive.

Press archives: metadata, link and short quotations only — never full copies.

---

## 🧪 Test-first roadmap

1. **Phase 0 — Foundations:** repo skeleton, CI that **fails** without tests, evidence vault with property tests (hash stability, append-only).
2. **Phase 1 — One source end-to-end:** a single collector → vault → extraction, with fixtures.
3. **Phase 2 — Graph + ground truth:** validate against already-public final judgments to measure recall, and against clean cases to measure false positives.
4. **Phase 3 — Review queue and dossier export.**
5. **Phase 4 — Scheduler and monitoring (24/7).**
6. **Phase 5 — Legal review and a pilot with a human newsroom.**

## 🔐 Security & ethics

- No secrets in the repository; configuration through environment variables.
- Dependencies pinned and audited; secret scanning in CI.
- See [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) for certainty labels, chain of custody, legal notes and red lines.

## 🤝 Relation to Inspector_IA

`Periodista_IA` is a new project with a new architecture. It borrows concepts (explainable risk score, graph analysis, ethics addendum) from [`Inspector_IA`](https://github.com/mechmind-dwv/Inspector_IA), but not its synthetic-fraud focus: here the input is **real public documents**, and the output is **sourced leads for human review**.

## 📬 Maintainer

Benjamín Cabeza Durán — [ia.mechmind@gmail.com](mailto:ia.mechmind@gmail.com)

AI tools used during development are development aids, not team members; their output is reviewed by the maintainer.

## 📄 License

MIT — see `LICENSE`. Ethical expectations are documented separately in `docs/METHODOLOGY.md` as a non-binding social contract, to keep the code OSI-compatible.
