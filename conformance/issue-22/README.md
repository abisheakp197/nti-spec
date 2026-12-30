# Issue #22 conformance schema

The exact JSON schema for the `incomplete_check` receipt block, contributed for #22:

- `incomplete_check.schema.json` — JSON Schema (draft 2020-12) for the block
  defined in NTI-1.md §6.1: a closed `reason` set (`tryLater`,
  `not_authoritative`, `internal_error`), the one-directional mapping onto the
  wire value `authority_not_determined` (§6.2), and an optional `registry_kind`
  (`revocation` | `trust`, the two registries §6.1 distinguishes).
- `examples.json` — three valid blocks (one per reason, matching the halt
  cases `nti-lgd-001` to `nti-lgd-003` in `vectors/public-test-vectors.json`)
  and five invalid blocks that the schema MUST reject, including the two the
  mapping rules exist to exclude: a block claiming the wire value
  `authority_valid` (an unavailable answer read as a good answer), and a
  receipt-side reason leaked onto the wire as a new wire value.

One rule the block schema cannot express, stated here because §6.2 states it:
the mapping is one-directional. A PAUSE record with no receipt attached — and
therefore no `incomplete_check` block — is still a well-formed record, and it
still reads `authority_not_determined` at the wire boundary. The wire value
never depends on the receipt's presence.

**License:** this schema and these examples are contributed under Apache-2.0
(SPDX-License-Identifier: Apache-2.0), as with the issue-18 vectors.
