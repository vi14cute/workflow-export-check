# Workflow Export Check

A small, offline QA tool for checking an n8n workflow export before you import or deploy it. It catches broken wiring and shows whether an edit removed connections or disabled a node. It does not run workflows, contact n8n, or need credentials.

## BA + QA portfolio

The [case study](docs/ba-qa-case-study.md) maps stakeholder needs to requirements, acceptance criteria, automated tests, and a UAT walkthrough.

## Try it

Requires Python 3.10 or newer. Unzip this project and open PowerShell in the extracted folder:

```powershell
py -3 workflow_check.py examples/baseline.json
py -3 workflow_check.py examples/edited.json --baseline examples/baseline.json
py -3 workflow_check.py examples/broken.json
```

On macOS or Linux, replace `py -3` with `python3`. Next, export a **single** workflow as JSON through n8n's workflow menu. Run `py -3 workflow_check.py your-workflow.json` locally. Use `--baseline previous.json` to review wiring changes, `--json` for machine-readable output, and `--strict` when warnings should fail CI.

| Code | Meaning |
|---|---|
| 0 | No structural errors. Comparison warnings don't fail the run unless strict mode is enabled. |
| 1 | Structural errors, or warnings in strict mode. |
| 2 | Could not read or decode an input file, or the command-line arguments were invalid. |

## Real-workflow pilot

The checker ran locally on a self-hosted n8n workflow export: **22 nodes, 20 connections, 0 errors, 0 warnings**. This was a single-export wiring check. The workflow was not run, and the export is not included. The synthetic `edited.json` and `broken.json` examples demonstrate the warnings and errors the pilot did not encounter.

## Try it on your own workflow

Export two versions of the same workflow and run:

```powershell
py -3 workflow_check.py current.json --baseline previous.json
```

If you try it, [share your feedback in GitHub Issues](https://github.com/vi14cute/workflow-export-check/issues). Tell us what changed, what the checker flagged or missed, and whether you'd use it in your review process. Please don't attach private workflow exports, credentials, or unredacted reports. A small synthetic example is enough to report a bug.

## Scope and privacy

- Compares nodes by name. A rename may show as a removed node and removed connections; warnings call for review, not automatic rollback.
- Detects node removals, newly disabled nodes, type changes and removed connections. Does not compare parameters, credentials, expression references, permissions, schedules, runtime behavior, or n8n version compatibility.
- Does not write to or upload your export. Reports can include workflow node names; review reports before sharing them. Examples are synthetic and contain no real integrations or credentials.
- If a real workflow passes the check, still test it in n8n before deploying it.

## Run tests

```powershell
py -3 -m unittest discover -s tests -v
```

This v0.1 prototype is [MIT-licensed](LICENSE) and is not affiliated with n8n.

