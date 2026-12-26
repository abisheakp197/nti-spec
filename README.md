# NTI Specification

> **Status (read first).** This is a *draft proposal* (version 1.0.0-draft) under public discussion, principally in the W3C AI Agent Protocol Community Group (public-agentprotocol). It is **not a ratified standard** and not the output of any accredited standards-development organization. Normative language (MUST/SHOULD) should be read as proposal language pending community review.

## Neutral Trust Infrastructure — Specification 1

[![License: CSL 1.0](https://img.shields.io/badge/License-Community%20Specification%201.0-lightgrey.svg)](./LICENSE)
[![OpenSSF Best Practices](https://bestpractices.coreinfrastructure.org/projects/10507/badge)](https://bestpractices.coreinfrastructure.org/projects/10507)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/abisheakp197/nti-spec/badge)](https://scorecard.dev/viewer/?uri=github.com/abisheakp197/nti-spec)
[![NTI Version](https://img.shields.io/badge/NTI--1-v1.0.0--draft-blue.svg)](./VERSION)

**Neutral Trust Infrastructure — Specification 1 (NTI-1)** is a draft specification for an open-source federated trust and execution-evidence layer for AI agents, robots and autonomous machines. Its purpose is to make execution evidence portable and independently verifiable across organisational boundaries: it defines what a producer must state, and what a receiver must check, before a record is treated as usable evidence.

Its three principal use cases are:

1. **Organisation-to-organisation evidence exchange** — one party produces evidence for an action; another verifies it with its own keys and its own expectation.
2. **Agent-to-agent delegation and verification** — a delegated capability, and the action taken under it, can be checked by a party that did not issue either.
3. **Machine-to-machine service delivery and reconciliation** — what was ordered, delivered and observed can be compared by both sides without a shared database.

NTI-1 defines formal requirements across five core pillars. It is not a payment or financial settlement protocol, not a general AI security product, and not a replacement for an identity, authorisation or observability system your organisation already runs; it is the layer that lets those systems' outputs be verified by someone else. MCP is one possible integration route, not the whole design.

---

## Read the Specification

- 📄 **[NTI-1 Specification (NTI-1.md)](./NTI-1.md)** — Full specification text including requirements, RFC 2119 terminology, and testable assertion suites.
- 📘 **[Attestation Gaps in Agentic AI Platforms (WHITE_PAPER_AGENTIC_ATTESTATION.md)](./WHITE_PAPER_AGENTIC_ATTESTATION.md)** — Case study of Apple's agent layer, plus an implementation blueprint for Swift FFI, App Intents, and PCC integration. Includes an explicit account of what remains unbuilt.
- 🛡️ **[Security Limits (SECURITY_LIMITS.md)](./SECURITY_LIMITS.md)** — Falsifiable statement of what a compromised agent still cannot do: thermodynamic forging bounds, separation of context, fail-closed defaults, audit immutability, and workload binding. Each limit names what it does *not* establish.
- 📜 **[RFC Amendments Folder (rfcs/)](./rfcs/)** — Active proposals, amendments, and governance discussions.
- 🧪 **[Conformance Examples (conformance/)](./conformance/)** — Official JSON examples and verification script for NTI-1 compliance testing.
- 🌐 **[Interoperability contributions (docs/interop/)](./docs/interop/w3c-cg-contribution-nti-receipts.md)** — A one-page contribution to the W3C AI Agent Protocol Community Group and an IETF Internet-Draft outline for execution-provenance receipts. Both are drafts for discussion; neither has been submitted, and no endorsement is claimed.
- ⚓ **[Neutral clearing anchor (docs/interop/clearing-anchor-extension.md)](./docs/interop/clearing-anchor-extension.md)** — A draft revision (`nti.wimse.interop/3`) that binds a redemption to an append-only log and to a single-use clearing position. Covers the sixth Merkle slot, the `anchor_verdict` and `clearing_verdict` layers, exact field bindings, the checkpoint statement and inclusion-proof rules, and the verdict table. Draft for review; not submitted to any body, and no endorsement is claimed.

---

## Start here if you are evaluating or integrating

The specification says what is required. The reference implementation repository is where you can run it, break it and integrate it: <https://github.com/abisheakp197/Neutral-Trust-Infrastructure>

| If you want to | Go to |
| :--- | :--- |
| understand NTI in a few minutes | [README](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/README.md) and [QUICKSTART](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/QUICKSTART.md) |
| install it and run a demonstration | [First Integration Kit](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/docs/first-integration-kit.md) |
| integrate it into an application you own | [Integration and evaluation guide](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/docs/integration-and-evaluation.md) |
| reproduce the tests and judge the claims yourself | [Technical evaluation guide](https://github.com/abisheakp197/Neutral-Trust-Infrastructure/blob/main/docs/technical-evaluation-guide.md) |
| read the normative text | [NTI-1.md](./NTI-1.md) and the [receipt formats](./docs/interop/) |
| run the published vectors | [`conformance/`](./conformance) and [`vectors/`](./vectors) |
| see who has done what, and what nobody has done | [ADOPTERS.md](./ADOPTERS.md) |

An evaluation is not an adoption, and this project reports the difference. No organisation uses NTI in a production workflow today.

---

## What NTI-1 Defines

NTI-1 specifies the **5 core pillars** that any compliant AI agent system MUST implement:

1. **Principal-Bound Identity** — Non-repudiable identifiers tied to the responsible legal party (human or enterprise), delegated to the agent via post-quantum signatures (ML-DSA-87, FIPS 204 — the standardised name for what FIPS 204 drafts called CRYSTALS-Dilithium5).
2. **Governance** — Zero-trust capability model enforcing granular caveats (expiration, max executions, value limits, and path restrictions).
3. **Consensus** — Byzantine Fault Tolerant (BFT) threshold decision validation for high-value multi-agent workflows.
4. **Audit** — Cryptographically tamper-evident, SHA-256 Merkle-chained event logs with exportable history.
5. **Persistence** — Self-verifying state persistence across restarts with integrity checks and HSM support.

---

## Compliance Levels

- **NTI-1 Level 1 (Basic)** — Requires Pillars 1 (Principal-Bound Identity) and 4 (Audit). Recommended for non-critical internal tools.
- **NTI-1 Level 2 (Full)** — Requires all 5 Pillars. The level a deployment would aim at when the workflow matters; it does not by itself make an implementation production-ready, and the reference implementation's limitations are listed in its repository.
- **NTI-1 Level 3 (Enterprise)** — Additionally requires Hardware Security Module (HSM) key storage and an operational audit trail. The levels are draft requirements for implementers to aim at; **the specification does not certify any of them, and this project holds no SOC 2, ISO 27001 or availability attestation.** No organisation has demonstrated any level against this draft. A deploying organisation's own auditors decide what its compliance obligations are, and NTI evidence is an input to that, not a substitute.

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

    subgraph VAL["Validation (no certification body exists)"]
        VAL_SCRIPT["Conformance Validator (conformance/validate.py)"]
        SELF["Self-assessed result published by the implementer"]
    end

    SPEC -->|Defines Rules & Requirements| LAYERS
    LAYERS -->|Enforces Specifications Across| LEVELS
    LEVELS -->|Requires Compliance From| IMPL
    IMPL -->|Generates Artifacts & Logs| VAL_SCRIPT
    CONF_TESTS -->|Provides Validation Suites| VAL_SCRIPT
    VAL_SCRIPT -->|Produces Evidence Of| SELF
```
