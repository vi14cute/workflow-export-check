# BA + QA case study: Catching broken workflow wiring before deployment

## Problem

A workflow can still import successfully after an edit that disconnects or disables its notification step. A visual review is hard to repeat as workflows grow. This case study uses a **synthetic daily digest** to demonstrate a reproducible release check; it does not claim a production incident was fixed.

## Stakeholders and scope

- **Workflow owner:** needs to know when an edit changes the path from schedule to digest preparation.
- **QA reviewer:** needs a repeatable check that can run without a real inbox, secrets, or an n8n instance.
- **Release reviewer:** needs a short report that separates broken structure from changes that might be intentional.

**In scope:** validating the exported workflow graph and comparing revisions. **Out of scope:** running an automation, inspecting credentials, proving a schedule fired, or verifying message delivery.

## Requirements and test coverage

| ID | Requirement | Acceptance criterion | Evidence |
|---|---|---|---|
| FR-01 | Validate exported wiring | Given a valid schedule-to-digest connection, the checker returns 0. If the target node is missing, it returns 1 and reports `E_TARGET`. | `test_pass`, `test_broken_wire` |
| FR-02 | Flag behavior-changing edits | Given a baseline and an edit that removes a connection and disables a node, report `W_EDGE_REMOVED` and `W_NODE_DISABLED`. | `test_comparison` |
| FR-03 | Support a release gate | Given the same edit in strict mode, return 1 so a review step can block release. Without strict mode, comparison warnings are advisory. | `test_strict` |
| FR-04 | Distinguish an invalid input file | Given unreadable or invalid JSON, return 2 and do not print the raw input or local file path in the error report. | `test_invalid_input`, `test_error_does_not_echo_file_path` |
| NFR-01 | Run offline with no package install | Given Python 3.10+, examples and tests use only the standard library. The checker reads the files and never executes workflow steps. | Source review and local test run |
| NFR-02 | Accept common export formatting | A valid UTF-8 export with a byte-order mark passes; non-main connection types and empty slots are supported. | `test_accept_bom`, `test_non_main_wires_and_empty_slots` |

## UAT walkthrough

1. Run the baseline fixture. Confirm two nodes and one connection pass validation.
2. Compare the edited fixture against the baseline. Review the removed connection and newly disabled node. Confirm the same edit fails in strict mode.
3. Run the broken fixture. Confirm the error identifies a wire to a missing node.
4. In a real release, confirm any intentional change, rerun the checker, then test the workflow in a staging n8n environment and verify the actual digest delivery separately.

## What to validate with users

Ask a reviewer to inspect two changed workflows with and without the checker. Record missed wiring changes and time to reach a release decision. Compare after a pilot; no time savings or live deployment results are claimed here.
