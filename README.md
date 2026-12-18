# NTI Specification

> **Status (read first).** This is a *draft proposal* (version 1.0.0-draft) under public discussion, principally in the W3C AI Agent Protocol Community Group (public-agentprotocol). It is **not a ratified standard** and not the output of any accredited standards-development organization. Normative language (MUST/SHOULD) should be read as proposal language pending community review.

## Neutral Trust Infrastructure — Specification 1

[![License: CSL 1.0](https://img.shields.io/badge/License-Community%20Specification%201.0-lightgrey.svg)](./LICENSE)
[![OpenSSF Best Practices](https://bestpractices.coreinfrastructure.org/projects/10507/badge)](https://bestpractices.coreinfrastructure.org/projects/10507)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/abisheakp197/nti-spec/badge)](https://scorecard.dev/viewer/?uri=github.com/abisheakp197/nti-spec)
[![NTI Version](https://img.shields.io/badge/NTI--1-v1.0.0--draft-blue.svg)](./VERSION)

**Neutral Trust Infrastructure — Specification 1 (NTI-1)** is a draft specification for post-quantum, zero-trust governance of autonomous AI agents. NTI-1 defines formal technical requirements across five core pillars, establishing verifiable trust, non-repudiation, and BFT multi-agent consensus for enterprise deployment environments.

---

## Read the Specification

- 📄 **[NTI-1 Specification (NTI-1.md)](./NTI-1.md)** — Full specification text including requirements, RFC 2119 terminology, and testable assertion suites.
- 📘 **[Attestation Gaps in Agentic AI Platforms (WHITE_PAPER_AGENTIC_ATTESTATION.md)](./WHITE_PAPER_AGENTIC_ATTESTATION.md)** — Case study of Apple's agent layer, plus an implementation blueprint for Swift FFI, App Intents, and PCC integration. Includes an explicit account of what remains unbuilt.
- 🛡️ **[Security Limits (SECURITY_LIMITS.md)](./SECURITY_LIMITS.md)** — Falsifiable statement of what a compromised agent still cannot do: thermodynamic forging bounds, separation of context, fail-closed defaults, audit immutability, and workload binding. Each limit names what it does *not* establish.
- 📜 **[RFC Amendments Folder (rfcs/)](./rfcs/)** — Active proposals, amendments, and governance discussions.
- 🧪 **[Conformance Examples (conformance/)](./conformance/)** — Official JSON examples and verification script for NTI-1 compliance testing.
- 🇪🇺 **[CEN Workshop packet (docs/cen/)](./docs/cen/cwa-proposal-tor.md)** — Proposal and Terms of Reference for a proposed CEN Workshop Agreement on action receipts, a draft normative text, and a gap analysis against the two JTC 21 texts in approval. Draft for a Workshop that has not yet been convened.
- 🌐 **[Interoperability contributions (docs/interop/)](./docs/interop/w3c-cg-contribution-nti-receipts.md)** — A one-page contribution to the W3C AI Agent Protocol Community Group and an IETF Internet-Draft outline for execution-provenance receipts. Both are drafts for discussion; neither has been submitted, and no endorsement is claimed.
- ⚓ **[Neutral clearing anchor (docs/interop/clearing-anchor-extension.md)](./docs/interop/clearing-anchor-extension.md)** — A draft revision (`nti.wimse.interop/3`) that binds a redemption to an append-only log and to a single-use clearing position, with a one-page [liaison summary](./docs/interop/liaison-summary-clearing-anchor.md). The specification defines four operator roles as interfaces, names no operator, and carries no fee or membership requirement. Draft for review; not submitted to any body, and no endorsement is claimed.

---

## What NTI-1 Defines

NTI-1 specifies the **5 core pillars** that any compliant AI agent system MUST implement:

1. **Principal-Bound Identity** — Non-repudiable identifiers tied to the responsible legal party (human or enterprise), delegated to the agent via post-quantum signatures (CRYSTALS-Dilithium5).
2. **Governance** — Zero-trust capability model enforcing granular caveats (expiration, max executions, value limits, and path restrictions).
3. **Consensus** — Byzantine Fault Tolerant (BFT) threshold decision validation for high-value multi-agent workflows.
4. **Audit** — Cryptographically tamper-evident, SHA-256 Merkle-chained event logs with exportable history.
5. **Persistence** — Self-verifying state persistence across restarts with integrity checks and HSM support.

---

## Compliance Levels

- **NTI-1 Level 1 (Basic)** — Requires Pillars 1 (Principal-Bound Identity) and 4 (Audit). Recommended for non-critical internal tools.
- **NTI-1 Level 2 (Full)** — Requires all 5 Pillars. Recommended for regulated production agent workflows.
- **NTI-1 Level 3 (Enterprise)** — Requires all 5 Pillars + Hardware Security Module (HSM) key storage, SOC 2 Type II, ISO 27001, and 99.99% availability SLA. Recommended for banking, healthcare, and government systems.

---

## How to Implement & Verify Compliance

### 1. Adopt the badge (30 seconds)

Add the NTI-1 scan to your repository:

```yaml
name: NTI-1 scan
on:
  push:
    branches: [ main ]
  pull_request:

permissions:
  contents: read

jobs:
  nti:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
      - uses: abisheakp197/nti-scan-action@v1
```

It is read-only: it needs no write access and never touches your `README.md`. The score, the estimated compliance profile and any findings appear in the job summary.

Two properties are deliberate, because a badge that overstates is worse than no badge:

- **A high-severity finding cannot produce a green badge.** Severity gates the colour before the score does.
- **A repository with no agent framework gets `n/a`, not 100/100.** This specification repository is documentation only, so it carries the live status badge below rather than a score:

[![NTI-1 scan](https://img.shields.io/github/actions/workflow/status/abisheakp197/nti-spec/nti-scan.yml?label=NTI-1%20scan)](https://github.com/abisheakp197/nti-spec/actions/workflows/nti-scan.yml)

Once your scan is running, add yourself to [ADOPTERS.md](./ADOPTERS.md) with a pull request that links to your public repository.

### 2. Reference SDKs & Integrations

The reference SDK implementation is [`ube-foundation`](https://pypi.org/project/ube-foundation/), available on PyPI (the crates.io page was reported broken on the public-agentprotocol list on 2026-10-30 and is no longer linked).

Framework integrations:

- [`langchain-nti`](https://pypi.org/project/langchain-nti/) — LangChain agent governance wrappers.
- [`crewai-nti`](https://pypi.org/project/crewai-nti/) — CrewAI multi-agent BFT consensus integration.
- [`autogen-nti`](https://pypi.org/project/autogen-nti/) — AutoGen zero-trust policy enforcement.

### 3. Verify Conformance

Run the official NTI-1 conformance validator against the example vectors or your system outputs:

```bash
python3 conformance/validate.py
```

---

## Governance & Contributing

The NTI-1 specification is maintained under the Community Specification License 1.0 (CSL). See [LICENSE](./LICENSE) and the full text in [LICENSE-SPEC](./LICENSE-SPEC).

Amendments are proposed via RFCs in the [rfcs/](./rfcs/) folder. Contribution rules, including the required DCO sign-off, are in [CONTRIBUTING.md](./CONTRIBUTING.md); the maintainer list is in [MAINTAINERS.md](./MAINTAINERS.md) and the decision process in [GOVERNANCE.md](./GOVERNANCE.md).

Open amendments:

- [RFC 0001 — Authorization Receipts](./rfcs/0001-authorization-receipts.md). Defines the receipt as a normative object produced by the same call as the verdict, and records that the reference engine does not implement it yet.

The versioning and publication process for the specification is documented in [RELEASE.md](./RELEASE.md). Organizations and projects that implement or build on NTI-1 are listed in [ADOPTERS.md](./ADOPTERS.md).

NTI is applying to become a Linux Foundation Decentralized Trust (LFDT) Lab. The proposal is in [LFDT-PROPOSAL.md](./LFDT-PROPOSAL.md); the current status against the LFDT requirements is in [LFDT-READINESS.md](./LFDT-READINESS.md).

---

## License

The specification, conformance vectors, and normative documentation are licensed under the **Community Specification License 1.0 (CSL)**. See [LICENSE](./LICENSE) and [LICENSE-SPEC](./LICENSE-SPEC).

The reference implementation's source code is licensed separately under Apache-2.0. See [LICENSE](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/LICENSE) in the reference implementation repository.

---

## Architecture

```mermaid
graph TD
    subgraph SPEC["NTI-1 Specification (The Rulebook)"]
        NTI1["NTI-1.md Specification"]
        RFCS["RFC Amendments"]
        CONF_TESTS["Testable Requirement Suites"]
    end

    subgraph LAYERS["Core Protocol Layers & 5 Pillars"]
        L1["Principal-Bound Identity Layer (PQC / Dilithium5)"]
        L2["Governance Layer (Capabilities & Caveats)"]
        L3["Consensus Layer (BFT Threshold Validation)"]
        L4["Audit Layer (SHA-256 Merkle Chain)"]
        L5["Persistence Layer (State Integrity & HSM)"]
    end

    subgraph LEVELS["Conformance Levels"]
        LVL1["Level 1: Basic (Principal-Bound Identity + Audit)"]
        LVL2["Level 2: Full (All 5 Pillars)"]
        LVL3["Level 3: Enterprise (5 Pillars + HSM + SLA + Audits)"]
    end

    subgraph IMPL["Reference Implementations & Frameworks"]
        RUST["Rust Core (ube-foundation)"]
        PY["Python SDK (ube-foundation)"]
        WRAP["Framework Wrappers (LangChain, CrewAI, AutoGen)"]
    end

    subgraph VAL["Validation & Certification"]
        VAL_SCRIPT["Conformance Validator (conformance/validate.py)"]
        CERT["NTI Registry / Certification"]
    end

    SPEC -->|Defines Rules & Requirements| LAYERS
    LAYERS -->|Enforces Specifications Across| LEVELS
    LEVELS -->|Mandates Compliance For| IMPL
    IMPL -->|Generates Artifacts & Logs| VAL_SCRIPT
    CONF_TESTS -->|Provides Validation Suites| VAL_SCRIPT
    VAL_SCRIPT -->|Verifies Compliance| CERT
```
